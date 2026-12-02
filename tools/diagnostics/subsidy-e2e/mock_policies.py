"""모의 온통청년 응답 — 실제 공고 제목(진단 출력 상위 100건)을 본뜬 항목. 날짜는 오늘 기준 상대값."""
import datetime, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
KST = datetime.timezone(datetime.timedelta(hours=9))
today = datetime.datetime.now(KST).date()
def d(n): return (today + datetime.timedelta(days=n)).strftime('%Y%m%d')
def rng(a, b): return f"{d(a)} ~ {d(b)}"
def iso(n): return (today + datetime.timedelta(days=n)).isoformat()
ALL = '0049010'; JALL = '0013010'
def P(no, nm, org='서울특별시', sprt='', expl='', kw='', l='', m='', per='', etc='', amin='19', amax='34', alim='Y',
      school=ALL, job=JALL, earn='0043001', sido='서울', dl=None, tgt='', ref='https://example.org/'+'x', apply_url=''):
    return dict(plcyNo=no, plcyNm=nm, sprvsnInstCdNm=org, rgtrInstCdNm=org, plcyExplnCn=expl, plcySprtCn=sprt,
        plcyKywdNm=kw, lclsfNm=l, mclsfNm=m, aplyYmd=per, bizPrdEtcCn=etc, sprtTrgtMinAge=amin, sprtTrgtMaxAge=amax,
        sprtTrgtAgeLmtYn=alim, aplyUrlAddr=apply_url, refUrlAddr1=ref, refUrlAddr2='', addAplyQlfcCndCn='', ptcpPrpTrgtCn=tgt,
        sbmsnDcmntCn='', schoolCd=school, jobCd=job, earnCndSeCd=earn, earnMinAmt='0', earnMaxAmt='0', earnEtcCn='',
        _sido=sido, _sg=[], _dl=dl if dl is not None else (iso(int(per.split('~')[1].strip()[:0] or 0)) if False else None))
def per_item(no, nm, start, end, **kw):
    p = P(no, nm, per=rng(start, end), **kw); p['_dl'] = iso(end); return p
items = [
 # --- 지금 신청 가능(마감일 있음)
 per_item('o1', '2026 청년 월세 지원', -20, 3, sprt='월 최대 20만원을 최대 12개월 지급', kw='보조금', l='주거', m='전월세 및 보증금'),
 per_item('o2', '미취업 청년 어학 및 자격증 응시료 지원(성북구)', -10, 1, sprt='응시료 최대 10만원 지원', kw='교육지원', l='일자리', m='취업'),
 per_item('o3', '기후동행카드(청년할인 서비스)', -30, 12, sprt='월 최대 7천원 환급', kw='바우처', l='복지문화', m='문화활동'),
 per_item('o4', '청년 국가장학금 지원', -15, 25, sprt='소득구간별 장학금 지급', kw='장학금', l='교육', m='교육비'),
 per_item('o5', '2026 서울청년문화패스 지원', -5, 6, sprt='연 20만원 문화비 지급', kw='바우처', amin='21', amax='23', l='복지문화', m='문화활동'),
 per_item('o6', '2026 자립준비청년 자립수당 지원', -50, 40, sprt='월 50만원 수당 지급', kw='보조금', l='복지문화', m='취약계층 및 금융지원'),
 per_item('o7', '청년 취업날개 서비스 지원', -3, 18, sprt='정장 무료 대여', kw='보조금', l='일자리', m='취업'),
 per_item('o8', '청년내일저축계좌', -90, 60, sprt='월 10만원 적립 시 정부 지원', kw='저축', l='복지문화', m='취약계층 및 금융지원'),
 per_item('o9', '청년 직무캠프 참여자 모집', -4, 9, sprt='직무교육 무료', kw='교육지원', l='일자리', m='취업'),
 per_item('o10', '2026 청년 몽땅 정보통 운영', -7, 14, sprt='청년 정책 정보 제공', kw='맞춤형상담서비스', l='참여권리', m='청년참여'),
 per_item('o11', '2026 중랑구 청년 창업 아카데미', -2, 20, sprt='창업 교육과 멘토링', kw='창업', l='일자리', m='창업'),
 per_item('o12', '청년 전세자금 이자 지원', -60, 80, sprt='전세대출 이자 최대 연 3% 지원', kw='금리혜택', l='주거', m='전월세 및 보증금'),
 per_item('o13', '청년 햇살론유스 운영', -30, 100, sprt='대출 한도 최대 1,200만원', kw='금리혜택', l='복지문화', m='취약계층 및 금융지원'),
 per_item('o14', '청년 특례 채무조정', -30, 100, sprt='채무 상환 부담 완화', kw='맞춤형상담서비스', l='복지문화', m='취약계층 및 금융지원'),
 per_item('o15', '청년 미래이음 대출', -30, 100, sprt='최대 500만원 대출', kw='금리혜택', l='복지문화', m='취약계층 및 금융지원'),
 # --- 혜택 아님(운영·모집)
 per_item('n1', '제11기 은평 청년네트워크 위원 모집', -5, 8, sprt='청년네트워크 활동', kw='교육지원', l='참여권리', m='청년참여'),
 per_item('n2', '2026 청년예술청 운영', -100, 20, sprt='예술 공간 운영 보조금', kw='보조금', l='복지문화', m='예술인지원'),
 per_item('n3', '2026 서울광역청년센터 운영', -100, 30, sprt='센터 운영, 청년 활동 수당 지급', kw='맞춤형상담서비스', l='참여권리', m='정책인프라구축'),
 per_item('n4', '2026 서울시 위원회 청년위촉 지정관리', -20, 15, sprt='위원 위촉', kw='맞춤형상담서비스', l='참여권리', m='청년참여'),
 per_item('n5', '중독관리통합지원센터 지원', -100, 60, sprt='센터 지원', kw='맞춤형상담서비스', l='복지문화', m='건강'),
 per_item('n6', '2026 청년취업사관학교 조성 및 운영', -50, 90, sprt='무료 교육과정', kw='교육지원', l='일자리', m='취업'),
]
# --- 실데이터 확인(2026-12-02 R4-0·R5)에서 나온 사례
items += [
 per_item('r1', '충남일자리종합센터 운영', -100, 29, sprt='면접수당 지원 : 지원 대상 구직자에게 면접 1회당 5만 원', kw='맞춤형상담서비스', l='일자리', m='취업'),
 per_item('r2', '부산 청년두드림센터 운영', -100, 29, sprt='스터디공간 제공, 취업상담', kw='맞춤형상담서비스', l='일자리', m='취업'),
 per_item('r3', '제6기 경기도 청년참여기구 모집', -5, 2, sprt='청년참여기구 활동', kw='맞춤형상담서비스', l='참여권리', m='청년참여'),
 per_item('r4', '2026 서울형 강소기업 육성 지원', -100, 29, sprt='근무환경개선금 지급', kw='보조금', l='일자리', m='재직자'),
 per_item('r5', '산업단지 일생활 균형 제도 확대(산단 행복일터 프로젝트)', -100, 8, sprt='기업 대상 상담·홍보', kw='맞춤형상담서비스', l='일자리', m='재직자'),
 per_item('r6', '로컬크리에이터 양성(로컬인서울)', -30, 40, sprt='창업 교육과 사업화 자금 대출 연계', kw='대출,창업', l='일자리', m='창업'),
 per_item('r7', '청년도약 인재양성 부트캠프', -30, 454, sprt='무료 교육과정', kw='교육지원', l='교육', m='미래역량강화'),
 per_item('r8', '청년 신체건강관리 지원(지역사회서비스 청년사업단)', -30, 760, sprt='ㅇ (지원내용) 지자체 공모, 선정심사 위원회 등을 통해 각 시도별 1~4개의 청년사업단을 선정 및 3년 운영', kw='맞춤형상담서비스', l='복지문화', m='건강'),
 per_item('r9', '내년 마감 청년 교육 지원', -10, 100, sprt='교육비 지원', kw='교육지원', l='일자리', m='취업'),
]
# --- R6·사용자 제보(2026-12-03): 도민리포터(#보조금), 기업 인건비 지원, 청년인턴·고교 장려금(개인 혜택 유지)
items += [
 per_item('s1', '도민리포터 운영(청년 분야)', -100, 29, sprt='청년의 시각에서 충남의 지역 콘텐츠와 청년정책을 발굴·취재하고, 도민리포터 활동을 통해 온라인으로 홍보', kw='보조금,맞춤형상담서비스', l='참여･기반', m='청년참여'),
 per_item('s2', '도민리포터 운영(청년 리포터)', -100, 29, sprt='청년정책 및 지역콘텐츠 홈페이지 게시', kw='보조금', l='참여･기반', m='청년참여'),
 per_item('s3', '게임사 프로젝트 현장교육 프로그램', -30, 20, sprt='ㅇ 게임기업 신규채용 인건비 지원 교육생 인건비의 50% 지원', kw='교육지원', l='일자리', m='취업'),
 per_item('s4', '사회복지시설 돌봄보조 인력 지원', -30, 21, sprt='(지원내용) 월 215만원 수준(세전)', kw='보조금', l='일자리', m='취업', alim='N'),
 per_item('s5', '고교 취업연계 장려금 지원', -30, 22, sprt='재직기간에 따라 1인 500만원 분할 지급', kw='보조금', l='일자리', m='취업', amin='17', amax='21', alim='N'),
]
# --- R9-5(2026-12-03) 연령 제한 여부(sprtTrgtAgeLmtYn)와 나이 숫자가 어긋나는 실데이터 유형
#     N인데 숫자가 있음 1,130건(위 s5: 17~21세·N), Y인데 숫자가 있음 454건, Y인데 0/0 714건, N이고 0/0 46건
items += [
 per_item('v1', '청년 생활안정 지원금', 60, 75, sprt='월 30만원 지급', kw='보조금', l='복지문화', m='취약계층 및 금융지원', amin='19', amax='39', alim='N'),
 per_item('v2', '연령 무관 생활안정 쿠폰 지원', 60, 76, sprt='1인 5만원 쿠폰 지급', kw='보조금', l='복지문화', m='취약계층 및 금융지원', amin='0', amax='99', alim='N'),
 per_item('v3', '지역 생활지원 상품권 지급', 60, 77, sprt='1인 10만원 상품권 지급', kw='보조금', l='복지문화', m='취약계층 및 금융지원', amin='0', amax='0', alim='Y'),
 per_item('v4', '청년 문화생활 지원금', 60, 78, sprt='연 10만원 지급', kw='보조금', l='복지문화', m='문화활동', amin='0', amax='0', alim='N'),
]
# --- R8-3(2026-12-03) 온통청년 원문 필드를 그대로 옮긴 사례: 키워드 '#바우처'만으로 현금·수당이 되던 프로그램·시설 공고, 단체 대상 보조금
items += [
 P('t1', '서산시 공동육아나눔터(장난감도서관) 운영', expl='- 공동육아나눔터 품앗이 활동 및 프로그램 운영 - 장난감도서관을 통한 장난감 대여 서비스 지원', sprt='장난감 대여 및 활동 프로그램 지원', kw='교육지원,맞춤형상담서비스,바우처', l='금융･복지･문화', m='문화활동 및 생활지원'),
 P('t2', '홍성 청년 4-H회 영농 공동과제포 운영', expl='기본 식량 작물인 벼 육묘 기술의 체계적 습득 및 회원간 협동심 고취', sprt='1개소', kw='바우처', l='금융･복지･문화', m='취약계층 및 금융지원'),
 P('t3', '부산 청년공간 오름라운지 운영', expl='지역사회 문제 발굴, 해결방안 모색 등 청년들의 문제해결 역량 강화, 청년들의 커뮤니티 및 프로그램 지원 등으로 청년공간 활성화', sprt='공간 대여, 체육·중식클래스, 원데이클래스 운영 등', kw='바우처', l='참여･기반', m='청년참여'),
 P('t4', '2026년 문화예술단체 및 생활예술동아리 지방보조금 지원 모집', expl='○ 구민 문화예술향유 관련 문화행사 사업 보조·지원 사업 ○ 문화예술단체 활동 및 생활문화예술동아리 활동 지원 사업', sprt='○ 문화예술단체 활동: 단체별 1,000천원 ~ 2,000천원 내외 ○ 생활문화예술동아리 활동: 단체별 1,000천원 ~ 1,500천원 내외 ○ 1단체 1사업 지원, 총사업비의 10% 이상 자부담 요건', kw='보조금', l='금융･복지･문화', m='문화활동 및 생활지원'),
 P('t5', '청년 생계급여 분리 지급 모의적용', expl='수급가구 청년이 부모 등 가구원과 생계,주거 달리하면 청년에게 본인 몫의 생계급여 직접 지급', sprt='(사업대상) 수급가구 20대 청년 (지원내용) 부모 등 가구원과 생계,주거 달리하면 청년에게 본인 몫의 생계급여 직접 지급', kw='맞춤형상담서비스', l='금융･복지･문화', m='취약계층 및 금융지원', amin='19', amax='29'),
]
# --- 상시(기간 없음)
for i, nm in enumerate(['청년도약계좌', '청년 희망적금 안내', '청년 마음건강 상담', '청년 주거상담센터 이용 안내', '청년 자격증 취득 비용 지원(상시)', '청년 교통비 지원']):
    p = P(f'a{i}', nm, sprt='상시 신청, 최대 50만원 지원', kw='보조금', l='복지문화', m='취약계층 및 금융지원', etc='상시'); items.append(p)
# --- 곧 열림(시작 전)
for i, (nm, s, e) in enumerate([('2027년 청년 인턴 1차 모집', 5, 25), ('청년 면접수당 신청', 9, 40), ('2027 청년 희망 일자리 지원', 20, 50)]):
    items.append(per_item(f'u{i}', nm, s, e, sprt='수당 지급', kw='보조금', l='일자리', m='취업'))
# --- 요건 데이터 비어 있음(상태 코드 없음)
for i, nm in enumerate(['청년 창업자금 지원', '서울시 청년 교육비 지원', '청년 기숙사 입주 지원']):
    items.append(per_item(f'k{i}', nm, -5, 10 + i, sprt='지원금 지급', kw='보조금', l='일자리', m='창업', school='', job=''))
# --- 지역 전용(경기) / 전국
items.append(per_item('g1', '경기도 청년 기본소득', -5, 7, sido='경기', sprt='분기 25만원 지역화폐 지급', kw='바우처', l='복지문화', m='문화활동'))
items.append(per_item('g2', '2026 신혼부부 청년 주거 지원', -5, 11, sprt='월세 지원', kw='보조금', l='주거', m='전월세 및 보증금'))
for p in items:
    if p['plcyNo'] in ('o4','o8','a0','a1','o7','o13','o14','o15','o6'):
        p['_sido']='ALL'; p['sprvsnInstCdNm']=p['rgtrInstCdNm']='보건복지부' if p['plcyNo'] not in ('o4','o7') else '고용노동부'
out = dict(resultCode=200, resultMessage='성공', result=dict(pagging=dict(totCount=len(items), sourceCount=len(items), partial=False, pageNum=1, pageSize=len(items)), youthPolicyList=items))
json.dump(out, open(os.path.join(HERE, 'mock_policies.json'), 'w', encoding='utf-8'), ensure_ascii=False)
print(len(items), 'items; today', today)
