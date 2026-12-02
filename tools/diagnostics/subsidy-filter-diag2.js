/* 지원금 목록 품질 진단 2 — https://www.check10.kr/subsidy 를 열고 목록이 뜰 때까지 5~10초 기다린 뒤,
   브라우저 개발자도구(F12) → Console 에 이 파일 내용 전체를 붙여 넣고 Enter. 화면 상태는 실행 후 원래대로 복구됩니다.
   출력(JSON 전체)을 복사해서 전달해 주세요. 사이트를 바꾸지 않고 읽기만 합니다.

   보는 것: 대표 시나리오(만 19~34세 · 서울 · 취업준비생)의 결과 상위 100건에 대해
   제목 · 유형 · 판정(조건 일치/공고 확인 필요) · 전국/지역 · 개인 혜택 판정 사유 · 어떤 '혜택 신호' 낱말 때문에 개인 혜택으로 통과했는지 ·
   특정 대상 전용으로 의심되는 낱말 · 태그 · 지원 대상 첫 줄. 그리고 결과 전체의 사유·낱말·유형 분포. */
(() => {
  const saved = { ageBand: state.ageBand, ageExact: state.ageExact, region: state.region, sigungu: state.sigungu, status: state.status, income: state.income, localOnly: state.localOnly, type: state.type };
  const short = (s, n) => String(s == null ? '' : s).replace(/\s+/g, ' ').trim().slice(0, n);
  const regionsOf = p => (p.regions && p.regions.length ? p.regions : [p.region]);
  const KW = /신혼|임신|임산부|출산|육아|자녀|한부모|장애|농업|농촌|농어|어업|귀농|귀촌|창업|소상공|군인|전역|병역|다문화|북한|보호종료|자립준비|1인\s*가구|여성|노인|어르신|청소년|아동|기초생활|차상위|수급/;

  state.ageBand = '19-34'; state.ageExact = null; state.region = '서울'; state.sigungu = '';
  state.status = 'jobseeker'; state.income = ''; state.localOnly = false; state.type = '전체';
  const all = sortedPolicies(conditionPolicies().filter(matchesLocalOnly));

  const rowOf = (p, i) => {
    const text = [p.title, p.benefit, (p.support || []).join(' ')].join(' ');
    const strong = INDIVIDUAL_BENEFIT_RE.exec(text);
    const kwTitle = KW.exec(p.title || '');
    const kwTarget = KW.exec((p.target || []).join(' '));
    return [
      String(i + 1),
      short(p.title, 40),
      p.type || '',
      fitStatus(p).label || '',
      regionsOf(p).indexOf('전국') !== -1 ? '전국' : regionsOf(p).join(','),
      'ind=' + short(p.individual && p.individual.reason, 24) + (p.individual && p.individual.ambiguous ? '(애매)' : ''),
      '신호=' + (strong ? strong[0] : '-'),
      '특정=' + (kwTitle ? '제목:' + kwTitle[0] : (kwTarget ? '대상:' + kwTarget[0] : '-')),
      short((p.tags || []).join(''), 30),
      short((p.target || [])[0], 46),
    ].join(' | ');
  };

  const count = (arr, f) => arr.reduce((m, p) => { const k = f(p); m[k] = (m[k] || 0) + 1; return m; }, {});
  const top = (obj, n) => Object.keys(obj).sort((a, b) => obj[b] - obj[a]).slice(0, n).reduce((o, k) => { o[k] = obj[k]; return o; }, {});

  const dist = {
    결과수: all.length,
    개인판정_사유: top(count(all, p => short(p.individual && p.individual.reason, 24)), 8),
    개인판정_애매: all.filter(p => p.individual && p.individual.ambiguous).length,
    혜택신호_낱말: top(count(all, p => { const m = INDIVIDUAL_BENEFIT_RE.exec([p.title, p.benefit, (p.support || []).join(' ')].join(' ')); return m ? m[0] : '-'; }), 14),
    유형: count(all, p => p.type || ''),
    판정: count(all, p => fitStatus(p).label || ''),
    전국_지역: count(all, p => regionsOf(p).indexOf('전국') !== -1 ? '전국' : '지역'),
    제목_특정대상낱말: all.filter(p => KW.test(p.title || '')).length,
    대상문구_특정대상낱말: all.filter(p => KW.test((p.target || []).join(' '))).length,
    제목_운영위원센터류: all.filter(p => /운영|위원|위촉|센터|네트워크|협의체|추진단|거점/.test(p.title || '')).length,
  };

  Object.assign(state, saved);
  const out = JSON.stringify({ 기준일: String(TODAY).slice(0, 15), 시나리오: '만19-34 + 서울 + 취업준비생', 분포: dist, 상위100: all.slice(0, 100).map(rowOf) }, null, 1);
  console.log(out);
  return out;
})()
