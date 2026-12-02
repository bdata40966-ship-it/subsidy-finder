/* 지원금 조회 필터 진단 — https://www.check10.kr/subsidy 를 열고 목록이 뜰 때까지 5~10초 기다린 뒤,
   브라우저 개발자도구(F12) → Console 에 이 파일 내용 전체를 붙여 넣고 Enter. 화면 상태는 실행 후 원래대로 복구됩니다.
   출력(JSON 전체)을 복사해서 전달해 주세요. 사이트를 바꾸지 않고 읽기만 합니다. */
(() => {
  const P = ALL_POLICIES, N = P.length;
  const pct = n => n + '건 (' + Math.round(n / N * 100) + '%)';
  const saved = { ageBand: state.ageBand, ageExact: state.ageExact, region: state.region, sigungu: state.sigungu, status: state.status, income: state.income, localOnly: state.localOnly, type: state.type };
  const regionsOf = p => (p.regions && p.regions.length ? p.regions : [p.region]);
  const run = (label, o) => {
    state.ageBand = o.ageBand || null; state.ageExact = null; state.region = o.region || ''; state.sigungu = '';
    state.status = o.status || ''; state.income = o.income || ''; state.localOnly = false; state.type = '전체';
    const list = conditionPolicies();
    const fit = { match: 0, income: 0, unknown: 0, none: 0 };
    list.forEach(p => { const k = fitStatus(p).key || 'none'; fit[k] += 1; });
    return { 시나리오: label, 결과수: list.length, 조건일치: fit.match, 소득확인필요: fit.income, 공고확인필요: fit.unknown, 비교조건없음: fit.none, 그중_전국공통: list.filter(p => regionsOf(p).indexOf('전국') !== -1).length };
  };
  const stats = {
    전체_정책수: N,
    마감_안_지난_정책: P.filter(isOpenPolicy).length,
    나이조건_없음: pct(P.filter(p => p.ageMin == null && p.ageMax == null).length),
    ageKnown_false: pct(P.filter(p => p.ageKnown === false).length),
    상태조건_비어있음: pct(P.filter(p => !(p.statuses && p.statuses.length)).length),
    statusKnown_false: pct(P.filter(p => p.statusKnown === false).length),
    소득조건_비어있거나_all: pct(P.filter(p => !(p.incomes && p.incomes.length) || p.incomes.indexOf('all') !== -1).length),
    incomeKnown_false: pct(P.filter(p => p.incomeKnown === false).length),
    전국_공통: pct(P.filter(p => regionsOf(p).indexOf('전국') !== -1).length),
    개인대상_아님: pct(P.filter(p => p.individual && p.individual.ok === false).length),
  };
  const rows = [
    run('조건 없음', {}),
    run('만19-34', { ageBand: '19-34' }),
    run('만19-34 + 서울', { ageBand: '19-34', region: '서울' }),
    run('만19-34 + 서울 + 취업준비생', { ageBand: '19-34', region: '서울', status: 'jobseeker' }),
    run('만19-34 + 서울 + 취업준비생 + 중위소득100%이하', { ageBand: '19-34', region: '서울', status: 'jobseeker', income: 'low' }),
    run('만19-34 + 경남', { ageBand: '19-34', region: '경남' }),
    run('만19-34 + 경남 + 직장인', { ageBand: '19-34', region: '경남', status: 'worker' }),
  ];
  // 대표 시나리오(만19-34·서울·취업준비생)의 실제 결과 상위 목록과 '특정 대상 전용' 의심 정책 수
  state.ageBand = '19-34'; state.ageExact = null; state.region = '서울'; state.sigungu = ''; state.status = 'jobseeker'; state.income = ''; state.localOnly = false; state.type = '전체';
  const top = sortedPolicies(conditionPolicies().filter(matchesLocalOnly));
  const KW = /신혼|임신|임산부|출산|육아|자녀|한부모|장애|농업|농촌|농어|어업|귀농|귀촌|창업|소상공|군인|전역|병역|다문화|북한|보호종료|자립준비|1인\s*가구|여성|노인|어르신|청소년|아동/;
  const kwHits = top.filter(p => KW.test([p.title, p.benefit].join(' ')));
  const sample = {
    결과수: top.length,
    특정대상_의심_정책수: kwHits.length,
    상위25건: top.slice(0, 25).map(p => (p.title || '').slice(0, 46) + ' | ' + (p.type || '') + ' | ' + fitStatus(p).label),
    특정대상_의심_예시15건: kwHits.slice(0, 15).map(p => (p.title || '').slice(0, 46)),
    유형별_건수: top.reduce((m, p) => { m[p.type] = (m[p.type] || 0) + 1; return m; }, {}),
  };
  Object.assign(state, saved);
  const out = JSON.stringify({ 기준일: String(TODAY).slice(0, 15), stats, rows, sample }, null, 1);
  console.log(out);
  return out;
})()
