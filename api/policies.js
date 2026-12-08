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

/* ── 남용 방지 ───────────────────────────────────────────────
 * 이 주소는 누구나 부를 수 있으므로, 그대로 두면 온통청년 API 일일 한도를
 * 남이 태워 버릴 수 있습니다. 두 겹으로 막습니다.
 *   1) 출처 검사 — 브라우저에서 온 요청의 Origin/Referer 호스트가 우리 사이트가 아니면 403.
 *      (Origin·Referer가 아예 없는 서버 간 호출은 통과시키되 아래 요청 수 제한을 받습니다)
 *   2) IP당 분당 요청 수 제한 — 인스턴스 메모리 기준이라 완벽하진 않지만,
 *      "무제한"을 "비싼 공격"으로 바꿉니다. 대부분은 엣지 캐시에서 끝나 함수까지 오지 않습니다.
 */
const ALLOWED_HOSTS = ['check10.kr', 'www.check10.kr'];
const RATE_LIMIT_PER_MIN = 60;
const RATE_LIMIT_WINDOW_MS = 60 * 1000;
const rateBuckets = new Map();

function hostOf(value) {
  if (!value) return '';
  try { return new URL(value).hostname.toLowerCase(); } catch (e) { return ''; }
}

function isAllowedOrigin(req) {
  const origin = req.headers && req.headers.origin;
  const referer = req.headers && req.headers.referer;
  if (!origin && !referer) return true;      // 서버 간 호출·모니터링
  const host = hostOf(origin || referer);
  if (!host) return false;
  return ALLOWED_HOSTS.indexOf(host) !== -1 || /\.vercel\.app$/.test(host);
}

function clientIp(req) {
  const xff = req.headers && req.headers['x-forwarded-for'];
  if (typeof xff === 'string' && xff.length) return xff.split(',')[0].trim();
  return (req.socket && req.socket.remoteAddress) || 'unknown';
}

function takeToken(ip) {
  const now = Date.now();
  if (rateBuckets.size > 5000) {
    for (const [key, bucket] of rateBuckets) {
      if (now - bucket.start >= RATE_LIMIT_WINDOW_MS) rateBuckets.delete(key);
    }
  }
  const bucket = rateBuckets.get(ip);
  if (!bucket || now - bucket.start >= RATE_LIMIT_WINDOW_MS) {
    rateBuckets.set(ip, { start: now, count: 1 });
    return { ok: true, remaining: RATE_LIMIT_PER_MIN - 1 };
  }
  bucket.count += 1;
  return {
    ok: bucket.count <= RATE_LIMIT_PER_MIN,
    remaining: Math.max(0, RATE_LIMIT_PER_MIN - bucket.count),
  };
}

/* 지역 판별 — 응답의 zipCd는 법정동 5자리 코드를 쉼표로 이은 값입니다.
 * 전국 정책은 시군구 코드를 200개 이상 달고 옵니다.
 * (2026년 행정구역 기준: 광주·전남은 코드 '12'를 함께 씁니다)
 *
 * SIGUNGU_CODE는 5자리 법정동 코드 → '시·도|시·군·구' 표입니다.
 * 2026-12 온통청년 응답 3,997건에 실제로 등장한 코드 262개를 모두 덮습니다.
 * 인천은 2026년 개편(중구·동구→제물포구, 서구→서해구·검단구)을 반영해
 * 옛 코드(28110·28140·28260)도 새 이름으로 이어 붙였습니다.
 */
const NATIONWIDE_CODE_MIN = 200;

const SIGUNGU_CODE = {
  '11110': '서울|종로구',
  '11140': '서울|중구',
  '11170': '서울|용산구',
  '11200': '서울|성동구',
  '11215': '서울|광진구',
  '11230': '서울|동대문구',
  '11260': '서울|중랑구',
  '11290': '서울|성북구',
  '11305': '서울|강북구',
  '11320': '서울|도봉구',
  '11350': '서울|노원구',
  '11380': '서울|은평구',
  '11410': '서울|서대문구',
  '11440': '서울|마포구',
  '11470': '서울|양천구',
  '11500': '서울|강서구',
  '11530': '서울|구로구',
  '11545': '서울|금천구',
  '11560': '서울|영등포구',
  '11590': '서울|동작구',
  '11620': '서울|관악구',
  '11650': '서울|서초구',
  '11680': '서울|강남구',
  '11710': '서울|송파구',
  '11740': '서울|강동구',
  '12110': '전남|목포시',
  '12130': '전남|여수시',
  '12150': '전남|순천시',
  '12170': '전남|나주시',
  '12190': '전남|광양시',
  '12210': '광주|동구',
  '12240': '광주|서구',
  '12270': '광주|남구',
  '12300': '광주|북구',
  '12330': '광주|광산구',
  '12710': '전남|담양군',
  '12720': '전남|곡성군',
  '12730': '전남|구례군',
  '12740': '전남|고흥군',
  '12750': '전남|보성군',
  '12760': '전남|화순군',
  '12770': '전남|장흥군',
  '12780': '전남|강진군',
  '12790': '전남|해남군',
  '12800': '전남|영암군',
  '12810': '전남|무안군',
  '12820': '전남|함평군',
  '12830': '전남|영광군',
  '12840': '전남|장성군',
  '12850': '전남|완도군',
  '12860': '전남|진도군',
  '12870': '전남|신안군',
  '26110': '부산|중구',
  '26140': '부산|서구',
  '26170': '부산|동구',
  '26200': '부산|영도구',
  '26230': '부산|부산진구',
  '26260': '부산|동래구',
  '26290': '부산|남구',
  '26320': '부산|북구',
  '26350': '부산|해운대구',
  '26380': '부산|사하구',
  '26410': '부산|금정구',
  '26440': '부산|강서구',
  '26470': '부산|연제구',
  '26500': '부산|수영구',
  '26530': '부산|사상구',
  '26710': '부산|기장군',
  '27110': '대구|중구',
  '27140': '대구|동구',
  '27170': '대구|서구',
  '27200': '대구|남구',
  '27230': '대구|북구',
  '27260': '대구|수성구',
  '27290': '대구|달서구',
  '27710': '대구|달성군',
  '27720': '대구|군위군',
  '28110': '인천|제물포구',
  '28125': '인천|제물포구',
  '28140': '인천|제물포구',
  '28155': '인천|영종구',
  '28177': '인천|미추홀구',
  '28185': '인천|연수구',
  '28200': '인천|남동구',
  '28237': '인천|부평구',
  '28245': '인천|계양구',
  '28260': '인천|서해구',
  '28275': '인천|서해구',
  '28290': '인천|검단구',
  '28710': '인천|강화군',
  '28720': '인천|옹진군',
  '30110': '대전|동구',
  '30140': '대전|중구',
  '30170': '대전|서구',
  '30200': '대전|유성구',
  '30230': '대전|대덕구',
  '31110': '울산|중구',
  '31140': '울산|남구',
  '31170': '울산|동구',
  '31200': '울산|북구',
  '31710': '울산|울주군',
  '41111': '경기|수원시',
  '41113': '경기|수원시',
  '41115': '경기|수원시',
  '41117': '경기|수원시',
  '41131': '경기|성남시',
  '41133': '경기|성남시',
  '41135': '경기|성남시',
  '41150': '경기|의정부시',
  '41171': '경기|안양시',
  '41173': '경기|안양시',
  '41192': '경기|부천시',
  '41194': '경기|부천시',
  '41196': '경기|부천시',
  '41210': '경기|광명시',
  '41220': '경기|평택시',
  '41250': '경기|동두천시',
  '41271': '경기|안산시',
  '41273': '경기|안산시',
  '41281': '경기|고양시',
  '41285': '경기|고양시',
  '41287': '경기|고양시',
  '41290': '경기|과천시',
  '41310': '경기|구리시',
  '41360': '경기|남양주시',
  '41370': '경기|오산시',
  '41390': '경기|시흥시',
  '41410': '경기|군포시',
  '41430': '경기|의왕시',
  '41450': '경기|하남시',
  '41461': '경기|용인시',
  '41463': '경기|용인시',
  '41465': '경기|용인시',
  '41480': '경기|파주시',
  '41500': '경기|이천시',
  '41550': '경기|안성시',
  '41570': '경기|김포시',
  '41590': '경기|화성시',
  '41591': '경기|화성시',
  '41593': '경기|화성시',
  '41595': '경기|화성시',
  '41597': '경기|화성시',
  '41610': '경기|광주시',
  '41630': '경기|양주시',
  '41650': '경기|포천시',
  '41670': '경기|여주시',
  '41800': '경기|연천군',
  '41820': '경기|가평군',
  '41830': '경기|양평군',
  '43111': '충북|청주시',
  '43112': '충북|청주시',
  '43113': '충북|청주시',
  '43114': '충북|청주시',
  '43130': '충북|충주시',
  '43150': '충북|제천시',
  '43720': '충북|보은군',
  '43730': '충북|옥천군',
  '43740': '충북|영동군',
  '43745': '충북|증평군',
  '43750': '충북|진천군',
  '43760': '충북|괴산군',
  '43770': '충북|음성군',
  '43800': '충북|단양군',
  '44130': '충남|천안시',
  '44131': '충남|천안시',
  '44133': '충남|천안시',
  '44150': '충남|공주시',
  '44180': '충남|보령시',
  '44200': '충남|아산시',
  '44210': '충남|서산시',
  '44230': '충남|논산시',
  '44250': '충남|계룡시',
  '44270': '충남|당진시',
  '44710': '충남|금산군',
  '44760': '충남|부여군',
  '44770': '충남|서천군',
  '44790': '충남|청양군',
  '44800': '충남|홍성군',
  '44810': '충남|예산군',
  '44825': '충남|태안군',
  '47111': '경북|포항시',
  '47113': '경북|포항시',
  '47130': '경북|경주시',
  '47150': '경북|김천시',
  '47170': '경북|안동시',
  '47190': '경북|구미시',
  '47210': '경북|영주시',
  '47230': '경북|영천시',
  '47250': '경북|상주시',
  '47280': '경북|문경시',
  '47290': '경북|경산시',
  '47730': '경북|의성군',
  '47750': '경북|청송군',
  '47760': '경북|영양군',
  '47770': '경북|영덕군',
  '47820': '경북|청도군',
  '47830': '경북|고령군',
  '47840': '경북|성주군',
  '47850': '경북|칠곡군',
  '47900': '경북|예천군',
  '47920': '경북|봉화군',
  '47930': '경북|울진군',
  '47940': '경북|울릉군',
  '48121': '경남|창원시',
  '48123': '경남|창원시',
  '48125': '경남|창원시',
  '48127': '경남|창원시',
  '48129': '경남|창원시',
  '48170': '경남|진주시',
  '48220': '경남|통영시',
  '48240': '경남|사천시',
  '48250': '경남|김해시',
  '48270': '경남|밀양시',
  '48310': '경남|거제시',
  '48330': '경남|양산시',
  '48720': '경남|의령군',
  '48730': '경남|함안군',
  '48740': '경남|창녕군',
  '48820': '경남|고성군',
  '48840': '경남|남해군',
  '48850': '경남|하동군',
  '48860': '경남|산청군',
  '48870': '경남|함양군',
  '48880': '경남|거창군',
  '48890': '경남|합천군',
  '50110': '제주|제주시',
  '50130': '제주|서귀포시',
  '51110': '강원|춘천시',
  '51130': '강원|원주시',
  '51150': '강원|강릉시',
  '51170': '강원|동해시',
  '51190': '강원|태백시',
  '51210': '강원|속초시',
  '51230': '강원|삼척시',
  '51720': '강원|홍천군',
  '51730': '강원|횡성군',
  '51750': '강원|영월군',
  '51760': '강원|평창군',
  '51770': '강원|정선군',
  '51780': '강원|철원군',
  '51790': '강원|화천군',
  '51800': '강원|양구군',
  '51810': '강원|인제군',
  '51820': '강원|고성군',
  '51830': '강원|양양군',
  '52111': '전북|전주시',
  '52113': '전북|전주시',
  '52130': '전북|군산시',
  '52140': '전북|익산시',
  '52180': '전북|정읍시',
  '52190': '전북|남원시',
  '52210': '전북|김제시',
  '52710': '전북|완주군',
  '52720': '전북|진안군',
  '52730': '전북|무주군',
  '52740': '전북|장수군',
  '52750': '전북|임실군',
  '52770': '전북|순창군',
  '52790': '전북|고창군',
  '52800': '전북|부안군',
};
// 표에 없는 옛 코드가 가리키는 시·군·구 (하나의 코드가 여러 곳에 걸치는 경우)
const SIGUNGU_CODE_EXTRA = {
  '28110': ['인천|영종구'],
  '28260': ['인천|검단구'],
};
// 시·도별 시·군·구 수 — 한 정책이 이 수의 60% 이상을 달고 있으면 '시·도 전체' 정책으로 봅니다.
const SIGUNGU_TOTAL = {
  서울: 25,
  전남: 22,
  광주: 5,
  부산: 16,
  대구: 9,
  인천: 11,
  대전: 5,
  울산: 5,
  경기: 31,
  충북: 11,
  충남: 15,
  경북: 22,
  경남: 18,
  제주: 2,
  강원: 18,
  전북: 14,
};
const SIDO_BY_PREFIX = {
  '11': '서울', '12': '광주', '26': '부산', '27': '대구', '28': '인천',
  '30': '대전', '31': '울산', '36': '세종', '41': '경기', '43': '충북',
  '44': '충남', '47': '경북', '48': '경남', '50': '제주', '51': '강원', '52': '전북',
};
const WIDE_RATIO = 0.6;

/* 지자체명이 org·정책명에만 남아 zipCd가 전국(200개 이상)으로 잘못 올라온 공고를 보정합니다.
 * 주관기관(없으면 등록기관)이 중앙부처·전국 공공기관이면 전국 그대로 두고,
 * 시·군·구 이름이 한 시·도에서만 쓰이는 경우에만 그 시·군·구 전용으로 좁힙니다.
 */
const SIDO_NAME_HINTS = {
  서울: ['서울특별시', '서울시'], 부산: ['부산광역시', '부산시'], 대구: ['대구광역시', '대구시'],
  인천: ['인천광역시', '인천시'], 광주: ['광주광역시'], 대전: ['대전광역시', '대전시'],
  울산: ['울산광역시', '울산시'], 세종: ['세종특별자치시', '세종시'], 경기: ['경기도'],
  강원: ['강원특별자치도', '강원도'], 충북: ['충청북도'], 충남: ['충청남도'],
  전북: ['전북특별자치도', '전라북도'], 전남: ['전라남도'], 경북: ['경상북도'],
  경남: ['경상남도'], 제주: ['제주특별자치도', '제주도'],
};
const CENTRAL_AGENCY_RE = /고용노동부|기획재정부|교육부|과학기술정보통신부|외교부|통일부|법무부|국방부|행정안전부|문화체육관광부|농림축산식품부|산업통상자원부|산업통상부|보건복지부|환경부|기후에너지환경부|여성가족부|국토교통부|해양수산부|중소벤처기업부|식품의약품안전처|금융위원회|공정거래위원회|방송미디어통신위원회|방송통신위원회|국민권익위원회|개인정보보호위원회|원자력안전위원회|국무조정실|국세청|관세청|조달청|통계청|경찰청|소방청|병무청|특허청|기상청|산림청|농촌진흥청|인사혁신처|법제처|국가보훈부|재외동포청|행정중심복합도시건설청|중앙선거관리위원회|감사원|방위사업청|질병관리청|한국고용정보원|한국장학재단|근로복지공단|서민금융진흥원|신용회복위원회|한국주택금융공사|한국자산관리공사|중소벤처기업진흥공단|소상공인시장진흥공단|한국산업인력공단|한국무역협회|대한무역투자진흥공사|창업진흥원|한국콘텐츠진흥원|한국문화예술위원회|한국청소년활동진흥원|한국청년기업가정신재단|한국사회적기업진흥원|한국보건산업진흥원|한국연구재단|한국과학창의재단|한국은행|금융감독원|기술보증기금|신용보증기금|한국수출입은행|한국산업은행|IBK기업은행|한국인터넷진흥원|한국지능정보사회진흥원|한국데이터산업진흥원/;
/* 2026년 전남·광주 통합으로 생긴 '전남광주통합특별시' 명의 공고는 등록기관 이름만으로는
 * 지역을 가릴 수 없어, zipCd가 전국(200개 이상)으로 올라오면 전국 공고처럼 새어 나갑니다.
 * 이 명의가 보이면 반드시 전남·광주 중 한 곳(또는 두 곳)으로 확정합니다.
 *  - '무안청사'(전남 도청 청사)나 '전남형'처럼 전남 쪽 표현, 전남 시·군 → 전남
 *  - '광주시청'이나 동구·서구·남구·북구·광산구 같은 광주 자치구 → 광주
 *  - 둘 다 해당하거나 어느 쪽인지 가릴 수 없으면 → 전남·광주
 */
const JEONNAM_GWANGJU_MARK_RE = /전남[ ]*[·,][ ]*광주|전남광주/;
const JEONNAM_HINT_RE = /무안청사|전남형|전라남도|전남도청|전남[ ]*(?:지역|청년|도민|출연|사업|정책)/;
const JEONNAM_SIGUNGU_RE = /목포시|여수시|순천시|나주시|광양시|담양군|곡성군|구례군|고흥군|보성군|화순군|장흥군|강진군|해남군|영암군|무안군|함평군|영광군|장성군|완도군|진도군|신안군/;
const GWANGJU_HINT_RE = /광주시청|광주광역시|광주[ ]*(?:시|지역|청년|시민)/;
const GWANGJU_GU_RE = /(?:동구|서구|남구|북구|광산구)(?![가-힣])/;

/** '전남광주통합특별시' 명의가 보이면 { sidos, sg }, 아니면 null */
function jeonnamGwangjuRegion(text) {
  const raw = String(text || '');
  if (!JEONNAM_GWANGJU_MARK_RE.test(raw)) return null;
  // '전남광주'는 두 지역을 함께 적은 말이라 지역 판별에서 걷어 냅니다.
  const rest = raw.replace(/전남[ ]*[·,][ ]*광주/g, ' ')
    .replace(/전남광주(?:통합)?특별시/g, ' ')
    .replace(/전남광주/g, ' ');
  const jeonnamSg = rest.match(JEONNAM_SIGUNGU_RE);
  const gwangjuGu = rest.match(GWANGJU_GU_RE);
  const jeonnam = Boolean(jeonnamSg) || JEONNAM_HINT_RE.test(rest);
  const gwangju = Boolean(gwangjuGu) || GWANGJU_HINT_RE.test(rest);
  const sidos = [];
  const sg = [];
  if (jeonnam && !gwangju) sidos.push('전남');
  else if (gwangju && !jeonnam) sidos.push('광주');
  else sidos.push('전남', '광주');        // 둘 다거나 가릴 수 없으면 두 지역 모두
  if (jeonnamSg && sidos.indexOf('전남') !== -1) sg.push('전남|' + jeonnamSg[0]);
  if (gwangjuGu && sidos.indexOf('광주') !== -1) sg.push('광주|' + gwangjuGu[0]);
  return { sidos: sidos, sg: sg };
}

const SIGUNGU_ONE_SIDO = (function () {
  const seen = {};
  const add = function (label) {
    const parts = label.split('|');
    (seen[parts[1]] = seen[parts[1]] || {})[parts[0]] = true;
  };
  Object.keys(SIGUNGU_CODE).forEach(function (key) { add(SIGUNGU_CODE[key]); });
  Object.keys(SIGUNGU_CODE_EXTRA).forEach(function (key) { SIGUNGU_CODE_EXTRA[key].forEach(add); });
  const out = {};
  Object.keys(seen).forEach(function (name) {
    const sidos = Object.keys(seen[name]);
    if (sidos.length === 1) out[name] = sidos[0];
  });
  delete out['광주시'];
  return out;
})();

function localGovRegion(item) {
  const title = String(item.plcyNm || '');
  if (/전국|수도권/.test(title)) return null;
  const host = String(item.sprvsnInstCdNm || '').trim() || String(item.rgtrInstCdNm || '').trim();
  if (!host || CENTRAL_AGENCY_RE.test(host)) return null;
  if (/경기도\s*광주시/.test(host + ' ' + String(item.rgtrInstCdNm || ''))) {
    return { sido: '경기', sg: ['경기|광주시'] };
  }
  const text = host + ' ' + String(item.rgtrInstCdNm || '') + ' ' + title;
  // 전남광주통합특별시 명의 공고는 전국으로 새지 않도록 전남·광주로 확정합니다.
  const jg = jeonnamGwangjuRegion(text + ' ' + String(item.plcyExplnCn || ''));
  if (jg) return { sido: jg.sidos.join(','), sg: jg.sg };
  const sidos = [];
  const sg = [];
  Object.keys(SIGUNGU_ONE_SIDO).forEach(function (name) {
    if (text.indexOf(name) === -1) return;
    const sido = SIGUNGU_ONE_SIDO[name];
    if (sidos.indexOf(sido) === -1) sidos.push(sido);
    if (sg.indexOf(sido + '|' + name) === -1) sg.push(sido + '|' + name);
  });
  if (!sidos.length) {
    Object.keys(SIDO_NAME_HINTS).forEach(function (sido) {
      if (SIDO_NAME_HINTS[sido].some(function (n) { return text.indexOf(n) !== -1; }) && sidos.indexOf(sido) === -1) sidos.push(sido);
    });
  }
  if (!sidos.length) return null;
  return { sido: sidos.join(','), sg: sg };
}



const memory = { at: 0, rows: null };

/* 로그에 남길 오류 문장 — 인증키가 절대 찍히지 않게 가립니다.
 * [규칙] 온통청년 요청 주소(UPSTREAM + '?' + params)에는 apiKeyNm=인증키가 들어 있으므로
 *        console.* 나 응답 본문에 그 주소나 params를 그대로 넣지 않습니다. 오류는 이 함수를 거쳐서만 기록합니다.
 */
function safeErrorText(err) {
  let text = String((err && err.message) || err || '알 수 없는 오류');
  const cause = err && err.cause && (err.cause.code || err.cause.message);
  if (cause) text += ' (' + String(cause) + ')';
  if (API_KEY) text = text.split(API_KEY).join('***');
  return text.replace(/apiKeyNm=[^&\s]*/g, 'apiKeyNm=***').slice(0, 300);
}

/* 받을 수 있는 주소 값과 형식. 지역(region)과 정책번호(plcyNo)는 아래에서 한 번 더 자세히 검사합니다. */
const QUERY_RULES = {
  plcyNo: /^[0-9A-Za-z]{1,30}$/,
  region: /^[가-힣]{0,4}$/,
  includeClosed: /^[01]?$/,
  rtnType: /^(json)?$/,
  pageNum: /^([1-9]|1[0-9]|20)?$/,
  pageSize: /^(100|1000)?$/,
  _: /^r[12]$/,
};

function firstValue(value) {
  if (Array.isArray(value)) return value[0];
  return value;
}

/** 응답 1건의 지역 — { sido: '충남,경기' | 'ALL', sg: ['충남|천안시', ...] }
 *  sg는 '그 시·군·구 전용'인 경우에만 채웁니다. 시·도 전체 정책은 비어 있습니다.
 */
function regionInfo(item) {
  const codes = String(item.zipCd || '')
    .split(',').map(function (c) { return c.trim(); }).filter(Boolean);
  if (codes.length >= NATIONWIDE_CODE_MIN) {
    // zipCd가 전국이어도 주관기관·정책명에 지자체가 명시돼 있으면 그 지역 전용으로 보정합니다.
    return localGovRegion(item) || { sido: 'ALL', sg: [] };
  }

  const names = {};      // 시·도 → { 시·군·구: true }
  const looseSido = {};  // 표에 없는 코드에서 추정한 시·도
  codes.forEach(function (code) {
    const key = code.slice(0, 5);
    const hit = SIGUNGU_CODE[key];
    if (hit) {
      const parts = hit.split('|');
      (names[parts[0]] = names[parts[0]] || {})[parts[1]] = true;
      (SIGUNGU_CODE_EXTRA[key] || []).forEach(function (extra) {
        const p = extra.split('|');
        (names[p[0]] = names[p[0]] || {})[p[1]] = true;
      });
    } else {
      const sido = SIDO_BY_PREFIX[key.slice(0, 2)];
      if (sido) looseSido[sido] = true;
    }
  });

  const sidos = [];
  const sg = [];
  Object.keys(names).forEach(function (sido) {
    const list = Object.keys(names[sido]);
    sidos.push(sido);
    const total = SIGUNGU_TOTAL[sido] || 0;
    if (total && list.length >= Math.ceil(total * WIDE_RATIO)) return;   // 시·도 전체 정책
    list.forEach(function (name) { sg.push(sido + '|' + name); });
  });
  Object.keys(looseSido).forEach(function (sido) {
    if (sidos.indexOf(sido) === -1) sidos.push(sido);
  });
  if (!sidos.length) return localGovRegion(item) || { sido: 'ALL', sg: [] };
  return { sido: sidos.join(','), sg: sg };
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

/** 링크는 중간을 자르면 엉뚱한 주소가 되므로 자르지 않습니다(비정상적으로 긴 값만 1,000자에서 막음). */
function cleanUrl(text) {
  return String(text == null ? '' : text).trim().slice(0, 1000);
}

/** 원본 1건 → 화면이 쓰는 필드만 남긴 압축본 (긴 문장은 잘라 전송량을 줄입니다) */
function project(item) {
  const region = regionInfo(item);
  const period = String(item.aplyYmd || '').trim();
  return {
    plcyNo: item.plcyNo || '',
    plcyNm: clip(item.plcyNm, 70),
    sprvsnInstCdNm: clip(item.sprvsnInstCdNm || item.rgtrInstCdNm, 34),
    rgtrInstCdNm: clip(item.rgtrInstCdNm, 34),
    plcyExplnCn: clip(item.plcyExplnCn, 110),
    plcySprtCn: clip(item.plcySprtCn, 420),
    plcyKywdNm: clip(item.plcyKywdNm, 30),
    lclsfNm: String(item.lclsfNm || ''),
    mclsfNm: String(item.mclsfNm || ''),
    aplyYmd: period.slice(0, 30),
    bizPrdEtcCn: clip(item.bizPrdEtcCn, 16),
    sprtTrgtMinAge: String(item.sprtTrgtMinAge || ''),
    sprtTrgtMaxAge: String(item.sprtTrgtMaxAge || ''),
    sprtTrgtAgeLmtYn: String(item.sprtTrgtAgeLmtYn || ''),
    aplyUrlAddr: cleanUrl(item.aplyUrlAddr),
    refUrlAddr1: cleanUrl(item.refUrlAddr1),
    refUrlAddr2: cleanUrl(item.refUrlAddr2),
    addAplyQlfcCndCn: clip(item.addAplyQlfcCndCn, 220),
    ptcpPrpTrgtCn: clip(item.ptcpPrpTrgtCn, 160),
    sbmsnDcmntCn: clip(item.sbmsnDcmntCn, 180),
    schoolCd: String(item.schoolCd || ''),
    jobCd: String(item.jobCd || ''),
    earnCndSeCd: String(item.earnCndSeCd || ''),
    earnMinAmt: String(item.earnMinAmt || ''),
    earnMaxAmt: String(item.earnMaxAmt || ''),
    earnEtcCn: clip(item.earnEtcCn, 60),
    _sido: region.sido,
    _sg: region.sg,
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

  // 실패한 페이지는 잠시 뒤 다시 시도합니다(최대 3번, 간격을 점점 늘립니다).
  // 한 페이지(1,000건)만 빠져도 시·도별 목록이 크게 줄어 보이므로 끝까지 채워 봅니다.
  for (let attempt = 1; attempt <= 3; attempt++) {
    const still = pages.filter(function (p) { return !p.page; }).map(function (p) { return p.pageNum; });
    if (!still.length) break;
    await new Promise(function (resolve) { setTimeout(resolve, attempt * 400); });
    for (const pageNum of still) {
      try {
        const page = await fetchPage(pageNum);
        const slot = pages.filter(function (p) { return p.pageNum === pageNum; })[0];
        if (slot) slot.page = page;
      } catch (err) {
        console.error('[policies] page ' + pageNum + ' 재시도 ' + attempt + ' 실패: ' + safeErrorText(err));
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

  // 남용 방지 ① 다른 사이트에서 부르는 요청 차단
  if (!isAllowedOrigin(req)) {
    res.status(403).send(JSON.stringify({ resultCode: 403, resultMessage: '허용되지 않은 출처입니다.' }));
    return;
  }

  // 남용 방지 ② IP당 분당 요청 수 제한
  const limit = takeToken(clientIp(req));
  res.setHeader('X-RateLimit-Limit', String(RATE_LIMIT_PER_MIN));
  res.setHeader('X-RateLimit-Remaining', String(limit.remaining));
  if (!limit.ok) {
    res.setHeader('Retry-After', '60');
    res.status(429).send(JSON.stringify({ resultCode: 429, resultMessage: '요청이 너무 많습니다. 잠시 후 다시 시도해 주세요.' }));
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

  // 주소 뒤에 붙는 값은 정해진 이름·형식만 받습니다.
  // 아무 값이나 붙여 캐시를 피해 가며 온통청년을 반복 호출하는 것을 막기 위해서입니다.
  // (화면이 보내는 값: region, rtnType, pageNum, pageSize, 재시도 표시 _=r1·r2)
  const badParam = Object.keys(query).find(function (key) {
    const rule = QUERY_RULES[key];
    return !rule || !rule.test(String(firstValue(query[key]) || ''));
  });
  if (badParam) {
    res.status(400).send(JSON.stringify({ resultCode: 400, resultMessage: '요청 값이 올바르지 않습니다.' }));
    return;
  }

  try {
    // 1) 정책 1건 원본 (상세 화면용)
    const plcyNo = String(firstValue(query.plcyNo) || '').trim();
    if (plcyNo) {
      // 정책번호는 영문·숫자만(실제 20자리 숫자). 엉뚱한 값으로 온통청년을 반복 호출하지 못하게 막습니다.
      if (!/^[0-9A-Za-z]{1,30}$/.test(plcyNo)) {
        res.status(400).send(JSON.stringify({ resultCode: 400, resultMessage: '정책번호 형식이 올바르지 않습니다.' }));
        return;
      }
      const body = await fetchOne(plcyNo);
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
    if (region && !Object.prototype.hasOwnProperty.call(SIGUNGU_TOTAL, region) && region !== '세종') {
      res.status(400).send(JSON.stringify({ resultCode: 400, resultMessage: '지역 값이 올바르지 않습니다.' }));
      return;
    }
    if (region) {
      rows = rows.filter(function (r) {
        return r._sido === 'ALL' || r._sido.split(',').indexOf(region) !== -1;
      });
    }

    // 시·도 필터를 안 쓰는 화면을 위해 원본 전체 건수도 함께 남깁니다.
    // 일부 페이지를 못 받아온 응답은 짧게만 캐시해서 다음 요청에서 다시 채웁니다.
    res.setHeader('Cache-Control', collected.complete
      ? 'public, max-age=600, s-maxage=21600, stale-while-revalidate=86400'
      : 'public, max-age=0, s-maxage=10');   // 일부만 받은 응답은 엣지에 오래 두지 않습니다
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
    // 자세한 오류는 서버 기록(Vercel 로그)에만 남기고, 화면에는 일반 안내만 보냅니다.
    console.error('[api/policies] 온통청년 API 호출 실패: ' + safeErrorText(err));
    res.status(502).send(JSON.stringify({
      resultCode: 502,
      resultMessage: '온통청년 API 호출에 실패했습니다. 잠시 후 다시 시도해 주세요.',
    }));
  }
};
