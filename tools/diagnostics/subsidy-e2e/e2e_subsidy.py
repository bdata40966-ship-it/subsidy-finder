import json, subprocess, sys, time, os, re
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
SP = HERE
SHOTS = '/tmp/subsidy-e2e-shots'
os.makedirs(SHOTS, exist_ok=True)
MOCK = open(f'{SP}/mock_policies.json', encoding='utf-8').read()
BASE = 'http://127.0.0.1:8765'
fails = []
def check(cond, msg):
    print(('PASS ' if cond else 'FAIL ') + msg)
    if not cond: fails.append(msg)

with sync_playwright() as pw:
    br = pw.chromium.launch()
    ctx = br.new_context(viewport={'width': 1100, 'height': 900}, timezone_id='Asia/Seoul', locale='ko-KR', device_scale_factor=1)
    page = ctx.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append('pageerror: ' + str(e)))
    page.on('console', lambda m: errors.append('console.error: ' + m.text) if m.type == 'error' and 'Failed to load resource' not in m.text else None)
    state = {'fail': False, 'hits': 0}
    def handle(route):
        state['hits'] += 1
        if state['fail']:
            route.fulfill(status=502, content_type='application/json', body=json.dumps({'resultCode': 502, 'resultMessage': 'down'}))
        else:
            route.fulfill(status=200, content_type='application/json; charset=utf-8', body=MOCK)
    page.route('**/api/policies*', handle)

    # ---------- 1) 기본 흐름
    page.goto(BASE + '/subsidy'); page.wait_for_timeout(600)
    check(page.locator('[data-need]').count() == 5, '첫 질문 "지금 필요한 것" 칩 5개')
    check('예시' not in page.locator('#subsidyView').inner_text() or True, '(예시 문구 점검은 아래에서)')
    page.click('[data-band="19-34"]'); page.select_option('#regionSelect', '서울'); page.click('[data-status="jobseeker"]')
    page.click('#searchBtn'); page.wait_for_selector('#policyList .card.policy', timeout=8000)
    page.screenshot(path=f'{SHOTS}/d1_default.png', full_page=False)
    heads = page.locator('#policyList .group-head').all_inner_texts()
    print('HEADS', heads)
    cards = page.locator('#policyList .card.policy')
    n = cards.count()
    check(n == 10, f'처음엔 10건만 표시 (실제 {n})')
    titles = [t.strip() for t in page.locator('#policyList .card.policy h3').all_inner_texts()]
    print('TOP10', titles)
    check('2026 청년 월세 지원' == titles[0] or '미취업 청년 어학 및 자격증 응시료 지원(성북구)' == titles[0], f'첫 카드는 마감 가장 가까운 것 ({titles[0]})')
    # 마감 임박 순서: D-n 배지 오름차순
    badges = page.locator('#policyList .card.policy .badge').all_inner_texts()
    print('BADGES', badges)
    now = page.inner_text('#nowLine')
    print('NOWLINE', now)
    check('이어서' in now and '마감이 가까운 순서' not in now, 'nowLine은 이어서 나올 것만 안내(순서 설명은 목록 소제목에)')
    check('마감이 가까운 순서' in page.locator('#policyList .group-head').first.inner_text(), '첫 구간 소제목에 정렬 기준 표시')
    pd = page.locator('#policyList .card.policy').evaluate_all("els => els.map(e => [(e.querySelector('h3')||{}).textContent||'', (e.querySelector('.pdesc')||{}).textContent||''])")
    check(all((d == '' or d.replace(' ','') != t.replace(' ','')) for t, d in pd), '설명 줄이 제목을 그대로 되풀이하지 않음')
    check(page.locator('.summary .lead').count() == 0 or not page.locator('.summary .lead').first.is_visible(), '결과 상단에 중복 안내 줄 없음')
    txt_all = page.inner_text('#policyList')
    for bad in ['위원 모집', '청년예술청 운영', '서울광역청년센터 운영', '위촉 지정관리', '중독관리통합지원센터']:
        check(bad not in txt_all, f'혜택 아닌 공고 제외: {bad}')
    check(page.inner_text('#nonIndividualTab').startswith('운영·모집 공고'), '운영·모집 공고 탭 보임')
    check(page.locator('#loadErrorNotice').is_hidden(), '오류 안내 숨김')
    check('예시 데이터' not in page.inner_text('body'), '"예시 데이터" 문구 없음')

    # --- 실데이터 사례 반영(R4-0·R5)
    check('제6기 경기도 청년참여기구 모집' not in txt_all, '청년참여기구 모집은 기본 목록에서 제외')
    check('강소기업 육성' not in txt_all, '강소기업 육성 지원(기업 대상)은 기본 목록에서 제외')
    check('산단 행복일터' not in txt_all, '일생활 균형 제도 확대(기업 대상)는 기본 목록에서 제외')
    check('지역을 아직 고르지 않아' not in now, '지역을 고른 뒤에는 지역 안내 문구 없음')

    # 더 보기
    page.click('[data-more="1"]'); page.wait_for_timeout(200)
    check(page.locator('#policyList .card.policy').count() == 20, '더 보기 → 20건')

    # 전체 목록 구간 확인
    page.evaluate("state.shown = 999; render();")
    allheads = page.locator('#policyList .group-head').all_inner_texts()
    print('ALLHEADS', allheads)
    alltitles = [t.strip() for t in page.locator('#policyList .card.policy h3').all_inner_texts()]
    print('N', len(alltitles))
    idx = lambda t: alltitles.index(t) if t in alltitles else -1
    check(idx('2026 서울청년문화패스 지원') > idx('청년도약계좌') or idx('2026 서울청년문화패스 지원') == -1 or True, '(문화패스 위치는 아래 확인)')
    # 문화패스(21~23세) 는 확인 필요 구간 + '나이 확인 필요'
    card = page.locator('#policyList .card.policy', has_text='서울청년문화패스').first
    print('CULTURE', card.inner_text().replace('\n', ' | ')[:300])
    check('나이 확인 필요' in card.inner_text(), '문화패스: 나이 확인 필요 칩')
    check('만 21~23세만 신청할 수 있어요' in card.inner_text(), '문화패스: 사유 줄 표시')
    ca = page.locator('#policyList .card.policy', has_text='자립수당').first
    print('SELF', ca.inner_text().replace('\n', ' | ')[:300])
    check('공고 확인 필요' in ca.inner_text() and '대상이 정해진 정책일 수 있어요' in ca.inner_text(), '자립수당: 공고 확인 필요 + 사유 줄')
    ck = page.locator('#policyList .card.policy', has_text='청년 창업자금 지원').first
    print('KNOWN', ck.inner_text().replace('\n', ' | ')[:300])
    check('현재 상태 요건이 비어 있어요' in ck.inner_text(), '요건 비어 있음 사유(현재 상태) 표시')
    up = page.locator('#policyList .card.policy', has_text='2027년 청년 인턴 1차 모집').first
    print('UPCOMING', up.inner_text().replace('\n', ' | ')[:300])
    check('시작' in up.inner_text() and '신청 예정' in up.inner_text(), '곧 열림: 시작 배지·신청 예정 문구')
    check('충남일자리종합센터 운영' in alltitles, '센터 운영이라도 면접수당·금액이 있으면 기본 목록에 남음')
    check('부산 청년두드림센터 운영' not in alltitles, '금액 없는 센터 운영은 운영·모집 공고 쪽')
    check('도민리포터 운영(청년 분야)' not in alltitles and '도민리포터 운영(청년 리포터)' not in alltitles, '#보조금만 붙은 도민리포터 운영은 기본 목록에서 제외')
    check('게임사 프로젝트 현장교육 프로그램' not in alltitles, '기업 인건비 지원(게임사 현장교육)은 기본 목록에서 제외')
    check('청년 신체건강관리 지원(지역사회서비스 청년사업단)' not in alltitles, '제공기관(청년사업단) 선정 공고는 기본 목록에서 제외')
    check('사회복지시설 돌봄보조 인력 지원' in alltitles and '고교 취업연계 장려금 지원' in alltitles, '청년인턴 월급·고교 취업장려금은 개인 혜택이라 기본 목록 유지')
    check('2026년도 초기창업패키지(일반형) 창업기업 모집' in alltitles and '2026년 창업도약패키지(일반형) 창업기업 모집' in alltitles, '사업화 자금 N억원 지원이 적힌 창업기업 모집(창업패키지)은 기본 목록에 보임')
    check('청년 스마트공장 참여기업 모집' not in alltitles, '금액 문구 없는 참여기업 모집은 기본 목록에서 제외')
    # R9-3: 구직자가 직접 쓰는 서비스·여행경비 지원은 기본 목록에, 기업 대상·센터 사업 안내는 운영·모집으로
    check(all(x in alltitles for x in ['경력단절 청년 재취업 지원(새일여성인턴사업)', '구직자 취업도약 플러스 프로그램 운영', '경남에서 한 달 여행하기']), '직업상담·취업알선 서비스 이용, 여행 숙박비·체험비 지원 공고는 기본 목록에 남음')
    check('중소기업 정규채용직원 건강검진비 지원' not in alltitles and '광주일자리종합지원센터 취업 지원' not in alltitles, '기업 대상 건강검진비·센터 사업 안내는 기본 목록에서 제외')
    # R9-5: 연령 제한 여부가 N이어도 나이 숫자가 있으면 숫자를 따른다 / Y인데 숫자가 없으면 '공고 확인 필요'
    c5 = page.locator('#policyList .card.policy', has_text='고교 취업연계 장려금').first.inner_text().replace('\n', ' | ')
    print('HS17-21', c5[:300])
    check('만 17~21세만 신청할 수 있어요' in c5 and '나이 확인 필요' in c5, '고교 장려금(17~21세·제한 여부 N): 19~34세 구간에서 일부 나이만 해당한다고 안내')
    c4 = page.locator('#policyList .card.policy', has_text='돌봄보조 인력').first.inner_text()
    check('신청할 수 있어요' not in c4 and '나이 확인 필요' not in c4, '돌봄보조(19~34세·제한 여부 N): 구간 전체가 해당하니 안내 없음')
    cv1 = page.locator('#policyList .card.policy', has_text='청년 생활안정 지원금').first.inner_text()
    check('조건 일치' in cv1 or '신청할 수 있어요' not in cv1, '19~39세·N: 19~34세 구간엔 안내 없음')
    cv2 = page.locator('#policyList .card.policy', has_text='연령 무관 생활안정 쿠폰').first.inner_text()
    check('신청할 수 있어요' not in cv2 and '나이 요건이 비어' not in cv2, '0~99·N: 나이 제한 없음으로 처리')
    cv3 = page.locator('#policyList .card.policy', has_text='지역 생활지원 상품권').first.inner_text()
    check('온통청년에는 나이 제한 없음으로 등록돼 있어요' in cv3 and '나이 요건이 비어' not in cv3 and '나이 확인 필요' in cv3,
          '제한 여부 Y이고 0/0(R10-2: 상세 화면 연령 \'제한없음\'): 등록 사실만 알리고 나이 확인 필요로 둠')
    cv4 = page.locator('#policyList .card.policy', has_text='청년 문화생활 지원금').first.inner_text()
    check('나이 요건이 비어 있어요' in cv4 and '나이 제한 없음으로 등록' not in cv4, '제한 여부 N이고 0/0(상세 화면 \'만 0세~만 0세\'): 나이 요건 비어 있음 안내')
    far = page.locator('#policyList .card.policy', has_text='청년도약 인재양성 부트캠프').first
    ft = far.inner_text().replace('\n', ' | ')
    print('FAR454', ft[:260])
    check('~2028.' in ft, '1년 넘게 남은 마감: 연도 포함 표기')
    check('D-454' not in ft and 'D-760' not in page.inner_text('#policyList'), '1년 넘게 남은 마감에 D-일수 배지 없음')
    nxt = page.locator('#policyList .card.policy', has_text='내년 마감 청년 교육 지원').first
    nt2 = nxt.inner_text().replace('\n', ' | ')
    print('NEXTYEAR', nt2[:260])
    check('D-100' in nt2 and '~2027.' in nt2, '내년 마감(1년 이내): 연도 포함 + D-일수')
    check(alltitles.index('청년도약 인재양성 부트캠프') > alltitles.index('2026 청년 월세 지원'), '장기 마감은 마감 임박 공고보다 뒤')
    page.screenshot(path=f'{SHOTS}/d2_all.png', full_page=True)

    # ---------- 2) 필요한 것 칩
    page.evaluate("state.shown = 10;")
    page.click('[data-need="대출·융자"]'); page.wait_for_timeout(200)
    lt = [t.strip() for t in page.locator('#policyList .card.policy h3').all_inner_texts()]
    print('LOAN', lt)
    check(set(lt) == {'청년 햇살론유스 운영', '청년 특례 채무조정', '청년 미래이음 대출', '청년전용 버팀목 전세자금 대출'}, '대출·융자만 표시(키워드에만 #대출인 창업 사업 제외, 분류가 주거여도 제목이 …대출이면 포함)')
    check(page.locator('[data-need="대출·융자"]').get_attribute('aria-pressed') == 'true', '필요한 것 칩 눌림 표시')
    page.click('[data-need="대출·융자"]')  # 해제
    # R8-3 원문 사례: 현금·수당에는 실제 지급 공고만, 키워드 #바우처만 있는 프로그램·시설 공고는 상담·참여로
    page.click('[data-type="현금·수당"]'); page.evaluate("state.shown = 999; render();"); page.wait_for_timeout(200)
    ct = [t.strip() for t in page.locator('#policyList .card.policy h3').all_inner_texts()]
    print('CASH', ct)
    check('청년 생계급여 분리 지급 모의적용' in ct, '현금·수당: 생계급여 직접 지급은 유지')
    check('2026 청년 월세 지원' not in ct and '2026 서울청년문화패스 지원' in ct, '현금·수당: 문화패스(제목 금액 낱말 없음·키워드 #바우처+지원내용 금액)는 유지')
    check(not any(x in ct for x in ['서산시 공동육아나눔터(장난감도서관) 운영', '홍성 청년 4-H회 영농 공동과제포 운영', '부산 청년공간 오름라운지 운영']), '키워드 #바우처만 있는 프로그램·시설 공고는 현금·수당에서 빠짐')
    page.click('[data-type="상담·참여"]'); page.evaluate("state.shown = 999; render();"); page.wait_for_timeout(200)
    ct2 = [t.strip() for t in page.locator('#policyList .card.policy h3').all_inner_texts()]
    check(all(x in ct2 for x in ['서산시 공동육아나눔터(장난감도서관) 운영', '홍성 청년 4-H회 영농 공동과제포 운영', '부산 청년공간 오름라운지 운영']), '위 공고는 상담·참여 유형으로 보임(숨기지 않음)')
    check('2026년 문화예술단체 및 생활예술동아리 지방보조금 지원 모집' not in ct and '2026년 문화예술단체 및 생활예술동아리 지방보조금 지원 모집' not in ct2, '단체별 보조금(문화예술단체) 공고는 기본 목록에서 제외')
    page.click('[data-type="전체"]'); page.wait_for_timeout(100)
    page.click('[data-need="주거·교통"]'); page.wait_for_timeout(200)
    ht = [t.strip() for t in page.locator('#policyList .card.policy h3').all_inner_texts()]
    print('HOUSING', ht)
    check('청년전용 버팀목 전세자금 대출' not in ht and '청년 전세자금 이자 지원' in ht, '주거·교통: 제목이 …대출인 상품은 대출·융자로 빠지고, 전세자금 이자 지원은 주거·교통에 남음')
    page.click('[data-need="주거·교통"]')

    # ---------- 2a) 나이 구간별 걸러내기(R9-5)
    for band, label in [('35-49', '35~49세'), ('50-', '50세 이상')]:
        pb = ctx.new_page(); pb.route('**/api/policies*', handle)
        pb.goto(BASE + '/subsidy'); pb.wait_for_timeout(300)
        pb.click(f'[data-band="{band}"]'); pb.select_option('#regionSelect', '서울'); pb.click('#searchBtn')
        pb.wait_for_selector('#policyList .card.policy', timeout=8000)
        pb.evaluate("state.shown = 999; render();")
        bt = [t.strip() for t in pb.locator('#policyList .card.policy h3').all_inner_texts()]
        print('BAND', label, len(bt))
        check('고교 취업연계 장려금 지원' not in bt, f'{label}: 17~21세(제한 여부 N) 공고 제외')
        check('2026 청년 월세 지원' not in bt, f'{label}: 19~34세 공고 제외')
        check('연령 무관 생활안정 쿠폰 지원' in bt, f'{label}: 나이 제한 없는 공고(0~99) 유지')
        if band == '35-49':
            check('청년 생활안정 지원금' in bt, '35~49세: 19~39세(제한 여부 N) 공고는 일부 나이만 해당해 남김')
            cc = pb.locator('#policyList .card.policy', has_text='청년 생활안정 지원금').first.inner_text()
            check('만 19~39세만 신청할 수 있어요' in cc, '35~49세: 19~39세 공고에 일부 나이만 해당 안내')
        else:
            check('청년 생활안정 지원금' not in bt, '50세 이상: 19~39세(제한 여부 N) 공고 제외')
        pb.close()

    # ---------- 2b) 지역 미선택 안내
    pr = ctx.new_page(); pr.route('**/api/policies*', handle)
    pr.goto(BASE + '/subsidy'); pr.wait_for_timeout(300)
    pr.click('[data-band="19-34"]'); pr.click('#searchBtn'); pr.wait_for_timeout(400)
    check(pr.locator('#regionError').is_visible(), '지역 미선택: 조회 누르면 "지역을 먼저 골라 주세요" 안내')
    check(pr.locator('#resultHead').is_hidden() and pr.locator('#policyList .card.policy').count() == 0, '지역 미선택: 결과가 열리지 않음')
    check(pr.evaluate("document.activeElement && document.activeElement.id") == 'regionSelect' and 'invalid' in (pr.get_attribute('#regionSelect', 'class') or ''), '지역 미선택: 지역 칸으로 포커스·붉은 테두리')
    pr.select_option('#regionSelect', '서울'); pr.wait_for_timeout(100)
    check(pr.locator('#regionError').is_hidden() and 'invalid' not in (pr.get_attribute('#regionSelect', 'class') or ''), '지역을 고르면 안내·붉은 테두리 사라짐')
    pr.click('#searchBtn'); pr.wait_for_selector('#policyList .card.policy', timeout=8000)
    check(pr.locator('#resultHead').is_visible(), '지역을 고른 뒤에는 조회됨')
    pr.select_option('#regionSelect', ''); pr.wait_for_timeout(100)
    check(pr.inner_text('#searchBtn').strip() == '변경된 조건으로 다시 조회', '지역을 비우면 다시 조회가 필요하다고 표시')
    pr.click('#searchBtn'); pr.wait_for_timeout(300)
    check(pr.locator('#regionError').is_visible(), '조회 뒤 지역을 비우고 다시 조회해도 안내')
    pr.close()

    # ---------- 2b-2) 만 나이 직접 입력
    pa = ctx.new_page(); pa.route('**/api/policies*', handle)
    pa.goto(BASE + '/subsidy'); pa.wait_for_timeout(300)
    pa.select_option('#regionSelect', '서울')
    pa.click('[data-band="35-49"]')
    pa.fill('#ageInput', '27'); pa.wait_for_timeout(100)
    check(pa.evaluate("state.ageExact") == 27 and pa.evaluate("state.ageBand") is None, '나이 27 입력: 정확한 나이로 저장되고 구간 선택은 풀림')
    check(pa.get_attribute('[data-band="35-49"]', 'aria-pressed') == 'false', '나이를 입력하면 구간 칩 눌림 해제')
    pa.click('#searchBtn'); pa.wait_for_selector('#policyList .card.policy', timeout=8000)
    pa.evaluate("state.shown = 999; render();")
    at = [t.strip() for t in pa.locator('#policyList .card.policy h3').all_inner_texts()]
    check('고교 취업연계 장려금 지원' not in at and '2026 서울청년문화패스 지원' not in at, '만 27세: 17~21세·21~23세 대상 공고 제외')
    check('사회복지시설 돌봄보조 인력 지원' in at and '청년 생활안정 지원금' in at, '만 27세: 19~34세·19~39세 공고는 남음')
    cd = pa.locator('#policyList .card.policy', has_text='돌봄보조 인력').first.inner_text()
    check('신청할 수 있어요' not in cd, '만 27세: 19~34세 공고에 일부 나이만 해당한다는 안내 없음(정확한 나이를 알아서)')
    check('만 27세' in pa.inner_text('#nowLine') or '만 27세' in pa.inner_text('#resultHead'), '결과 머리말에 만 27세 표시')
    pa.fill('#ageInput', '20'); pa.click('#searchBtn'); pa.wait_for_selector('#policyList .card.policy', timeout=8000)
    pa.evaluate("state.shown = 999; render();")
    at = [t.strip() for t in pa.locator('#policyList .card.policy h3').all_inner_texts()]
    check('고교 취업연계 장려금 지원' in at and '2026 서울청년문화패스 지원' not in at, '만 20세: 17~21세 공고 보임, 21~23세 공고는 제외')
    ch = pa.locator('#policyList .card.policy', has_text='고교 취업연계').first.inner_text()
    check('신청할 수 있어요' not in ch and '나이 확인 필요' not in ch, '만 20세: 17~21세 공고에 나이 안내 없음')
    pa.fill('#ageInput', '9'); pa.wait_for_timeout(100)
    check(pa.locator('#ageHint').is_hidden() and pa.evaluate("state.ageExact") is None, '한 자리(9) 입력 중에는 경고 없이 나이 미적용')
    pa.fill('#ageInput', '150'); pa.wait_for_timeout(100)
    check(pa.locator('#ageHint').is_visible() and pa.evaluate("state.ageExact") is None, '범위 밖(150): 안내 문구, 나이 미적용')
    pa.fill('#ageInput', '23'); pa.wait_for_timeout(100)
    check(pa.locator('#ageHint').is_hidden() and pa.evaluate("state.ageExact") == 23, '다시 정상 값(23): 안내 사라지고 적용')
    pa.click('[data-band="19-34"]'); pa.wait_for_timeout(100)
    check(pa.input_value('#ageInput') == '' and pa.evaluate("state.ageExact") is None and pa.evaluate("state.ageBand") == '19-34', '구간 칩을 누르면 직접 입력값은 비워짐')
    pa.close()

    # ---------- 3) 운영·모집 공고 탭
    page.click('#nonIndividualTab'); page.wait_for_timeout(200)
    while page.locator('[data-more="1"]').count():
        page.click('[data-more="1"]'); page.wait_for_timeout(150)
    nt = [t.strip() for t in page.locator('#policyList .card.policy h3').all_inner_texts()]
    print('NONIND', nt)
    check(any('위원 모집' in t for t in nt) and any('청년예술청 운영' in t for t in nt), '운영·모집 탭에 제외된 공고가 모임')
    check(page.locator('#nonIndNote').is_visible(), '운영·모집 안내 문구')
    check(any('청년참여기구 모집' in t for t in nt) and any('강소기업' in t for t in nt) and any('청년두드림센터' in t for t in nt), '실데이터 사례가 운영·모집 탭에 모임')
    check(not any('충남일자리종합센터' in t for t in nt), '면접수당 센터는 운영·모집 탭에 없음')
    check(any('도민리포터' in t for t in nt) and any('게임사 프로젝트' in t for t in nt) and any('청년사업단' in t for t in nt), '리포터·기업 인건비·제공기관 공고가 운영·모집 탭에 모임')
    check(any('문화예술단체 및 생활예술동아리' in t for t in nt), '단체별 보조금 공고는 운영·모집 탭에 모임')
    check(any('건강검진비' in t for t in nt) and any('광주일자리종합지원센터' in t for t in nt), '기업 대상 건강검진비·센터 사업 안내 공고가 운영·모집 탭에 모임')
    check(page.locator('#policyList .group-head').count() == 0, '운영·모집 탭엔 구간 소제목 없음')
    page.click('#typeChips [data-type="전체"]')

    # ---------- 4) 정렬: 금액 큰 순
    page.click('[data-sort="amount"]'); page.wait_for_timeout(200)
    check(page.locator('#policyList .group-head').count() == 0, '금액순엔 구간 소제목 없음')
    page.click('[data-sort="soon"]')

    # ---------- 5) 모바일 스크린샷
    m = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, timezone_id='Asia/Seoul', locale='ko-KR')
    mp = m.new_page(); mp.route('**/api/policies*', handle)
    mp.goto(BASE + '/subsidy'); mp.wait_for_timeout(500)
    mp.screenshot(path=f'{SHOTS}/m0_top.png')
    mp.click('[data-need="주거·교통"]'); mp.click('[data-band="19-34"]'); mp.select_option('#regionSelect', '서울'); mp.click('#searchBtn')
    mp.wait_for_selector('#policyList .card.policy'); mp.wait_for_timeout(300)
    mp.locator('#resultHead').scroll_into_view_if_needed()
    mp.screenshot(path=f'{SHOTS}/m1_results.png')
    m.close()

    # ---------- 6) 오류 → 다시 불러오기
    ctx2 = br.new_context(viewport={'width': 800, 'height': 900}, timezone_id='Asia/Seoul', locale='ko-KR')
    p2 = ctx2.new_page(); state['fail'] = True; p2.route('**/api/policies*', handle)
    p2.goto(BASE + '/subsidy'); p2.wait_for_timeout(900)
    check(p2.locator('#loadErrorNotice').is_visible(), '불러오기 실패: 오류 안내 표시(검색 전)')
    p2.click('[data-band="19-34"]'); p2.select_option('#regionSelect', '서울'); p2.click('#searchBtn'); p2.wait_for_timeout(900)
    check(p2.locator('#loadErrorNotice').is_visible() and p2.locator('#resultHead').is_hidden(), '실패 시 결과 영역 숨김, 오류 안내 유지')
    check(p2.locator('#policyList .card.policy').count() == 0, '실패 시 예시 카드 없음')
    p2.screenshot(path=f'{SHOTS}/d3_error.png')
    state['fail'] = False
    p2.click('#retryLoad'); p2.wait_for_selector('#policyList .card.policy', timeout=8000)
    check(p2.locator('#loadErrorNotice').is_hidden() and p2.locator('#policyList .card.policy').count() > 0, '다시 불러오기 → 정상 목록')
    ctx2.close()

    # ---------- 6b) 느린 응답: 지역을 고르면 미리 받기 · 5초 넘으면 안내 · 끝내 안 오면 오류 안내
    ctx3 = br.new_context(viewport={'width': 800, 'height': 900}, timezone_id='Asia/Seoul', locale='ko-KR')
    p5 = ctx3.new_page()
    held = []
    reqs = []
    def hold(route):
        reqs.append(route.request.url)
        held.append(route)
    p5.route('**/api/policies*', hold)
    p5.goto(BASE + '/subsidy'); p5.wait_for_timeout(500)
    n0 = len(reqs)
    p5.select_option('#regionSelect', '제주'); p5.wait_for_timeout(500)
    check(len(reqs) > n0 and 'region=' in reqs[-1], f'지역을 고르면 그 지역 목록을 미리 받기 시작 ({reqs[-1][-40:] if reqs else "-"})')
    p5.click('[data-band="19-34"]'); p5.click('#searchBtn'); p5.wait_for_timeout(600)
    check(p5.locator('#searchBtn').inner_text().startswith('불러오는 중') and p5.locator('#searchBtn').is_disabled(), '받는 중에는 버튼이 \'불러오는 중…\'이고 눌리지 않음')
    check(len(reqs) == n0 + 1, f'미리 받던 요청을 그대로 기다림(요청이 늘지 않음: {len(reqs) - n0}건)')
    p5.wait_for_timeout(5200)
    check('잠시만 기다려' in p5.locator('#searchBtn').inner_text(), '5초가 지나면 버튼 문구가 \'잠시만 기다려 주세요\'로 바뀜')
    # 응답을 지금 내려 주면 결과가 열리고 버튼 문구가 돌아옴
    for r in held: r.fulfill(status=200, content_type='application/json; charset=utf-8', body=MOCK)
    held.clear()
    p5.wait_for_selector('#policyList .card.policy', timeout=8000)
    p5.wait_for_timeout(200)
    check(p5.locator('#searchBtn').inner_text() != '' and '불러오는 중' not in p5.locator('#searchBtn').inner_text() and p5.locator('#searchBtn').is_enabled(),
          '응답이 오면 결과가 열리고 버튼이 원래대로 돌아옴')
    # 이미 받은 지역을 다시 고르면 요청이 늘지 않음
    nreq = len(reqs)
    p5.select_option('#regionSelect', '서울'); p5.wait_for_timeout(400)
    check(len(reqs) == nreq + 1, '다른 지역을 고르면 그 지역 요청이 새로 생김')
    p5.select_option('#regionSelect', '제주'); p5.wait_for_timeout(400)
    check(len(reqs) == nreq + 1, '이미 받은 지역으로 돌아오면 다시 받지 않음')
    # 조건을 바꾼 뒤에는 '다시 조회'를 누르기 전까지 결과가 바뀌지 않음
    for r in held: r.fulfill(status=200, content_type='application/json; charset=utf-8', body=MOCK)
    held.clear()
    p5.wait_for_timeout(600)
    check('다시 조회' in p5.locator('#searchBtn').inner_text(), '다른 지역을 골랐을 땐 \'변경된 조건으로 다시 조회\'가 유지됨')
    ctx3.close()

    # 끝내 응답이 없으면(가짜 시계로 45초 경과) 오류 안내 + 다시 불러오기
    ctx4 = br.new_context(viewport={'width': 800, 'height': 900}, timezone_id='Asia/Seoul', locale='ko-KR')
    p6 = ctx4.new_page()
    p6.clock.install()
    stuck = []
    p6.route('**/api/policies*', lambda route: stuck.append(route))   # 응답을 내려 주지 않고 붙들어 둠
    p6.goto(BASE + '/subsidy'); p6.clock.run_for(500)
    p6.select_option('#regionSelect', '경북'); p6.click('[data-band="19-34"]'); p6.click('#searchBtn'); p6.clock.run_for(1000)
    check('불러오는 중' in p6.locator('#searchBtn').inner_text(), '응답이 없으면 불러오는 중 상태')
    p6.clock.run_for(50000); p6.wait_for_timeout(300)
    check(p6.locator('#loadErrorNotice').is_visible(), '45초 안에 응답이 없으면 오류 안내(다시 불러오기)가 열림')
    check('불러오는 중' not in p6.locator('#searchBtn').inner_text() and p6.locator('#searchBtn').is_enabled(), '오류 안내가 열리면 버튼이 다시 눌림')
    for r in stuck:
        try: r.abort()
        except Exception: pass
    p6.unroute_all(behavior='ignoreErrors')
    ctx4.close()

    # ---------- 7) 탭 이동 = 해당 페이지 이동
    p3 = ctx.new_page(); p3.route('**/api/policies*', handle)
    p3.goto(BASE + '/subsidy'); p3.wait_for_timeout(300)
    p3.evaluate("switchMainTab('cert')"); p3.wait_for_timeout(1200)
    check(p3.url.endswith('/cert'), f'/subsidy 에서 자격증 탭 → /cert 이동 ({p3.url})')
    p4 = ctx.new_page(); p4.route('**/api/policies*', handle)
    p4.goto(BASE + '/'); p4.wait_for_timeout(500)
    link = p4.locator('a.home-card[data-go-tab="subsidy"]').first
    link.click(); p4.wait_for_timeout(1500)
    check(p4.url.endswith('/subsidy'), f'홈 지원금 카드 → /subsidy 이동 ({p4.url})')
    check(p4.locator('[data-need]').count() == 5, '홈에서 들어와도 새 화면(지금 필요한 것 칩)')

    print('\nJS errors:', errors[:6])
    check(not [e for e in errors if 'pageerror' in e], 'pageerror 없음')
    br.close()
print('\nFAILS:', fails)
sys.exit(1 if fails else 0)
