"""cert_data.json 을 이 사이트가 쓸 최종 데이터로 고칩니다.

바꾸는 것
1) 폐지·개편 종목 교체: 반도체설계기사(폐지) 삭제 → 전자기사 / 반도체커스텀레이아웃산업기사 /
   반도체설비보전기능사 / 전기공사기사 추가, 식품기사 → 식품안전기사(2025 개편) 명칭 변경
2) 종목마다 slug / 등급 / 응시자격 근거(eduRule) / 공식 일정 링크 추가
3) 합격률: 2025 큐넷 국가기술자격통계연보 수치만 공식으로 표시하고 나머지 추정치는 삭제
4) NCS→전공 매핑을 실제 MAJOR_RECS 키로 교체 + 키워드 규칙 + fallback
5) MAJOR_RECS 의 반도체설계기사 참조 교체
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(HERE, "cert_data.json")
STATS_PATH = os.path.join(HERE, "qnet_stats_2025.json")

QNET_SCHEDULE = "https://www.q-net.or.kr/man001.do?gbn=1&gSite=Q"
QNET_MAIN = "https://www.q-net.or.kr"

# CERTS 키 -> qnet_stats_2025.json 키
STATS_KEY = {
    "건축기사": "건축기사",
    "산업안전기사": "산업안전기사",
    "웹디자인개발기능사": "웹디자인개발기능사",
    "위험물산업기사": "위험물산업기사",
    "일반기계기사": "일반기계기사",
    "전기기사": "전기기사",
    "전자기사": "전자기사",
    "정보처리기사": "정보처리기사",
    "토목기사": "토목기사",
    "품질경영기사": "품질경영기사",
    "화공기사": "화공기사",
    "전기공사기사": "전기공사기사",
    "반도체커스텀레이아웃산업기사": "반도체커스텀레이아웃산업기사",
    "반도체설비보전기능사": "반도체설비보전기능사",
    "식품안전기사": "식품안전기사",
    "대기환경기사": "대기환경기사",
    "수질환경기사": "수질환경기사",
}

LEGAL_LINE = ("전기기사|전기산업기사|전기공사기사|소방설비기사|산업안전기사|산업안전산업기사|"
              "건설안전기사|건축기사|토목기사|대기환경기사|수질환경기사|위험물산업기사|"
              "위험물기능사|간호사|임상병리사|방사선사|물리치료사|영양사|위생사")

# 개별 종목 보강 정보: slug, grade, eduRule, 일정 문구, 공식 일정 링크
META = {
    "물류관리사": dict(slug="logistics-manager", grade="국가전문자격", eduRule="open",
                        schedule="연 1회(7월)", scheduleUrl="https://www.q-net.or.kr/man001.do?gId=61&gSite=L&id="),
    "신용분석사 / AFPK": dict(slug="credit-analyst-afpk", grade="민간", eduRule="open",
                        schedule="연 2~3회", scheduleUrl="https://www.kbi.or.kr"),
    "정보보안기사": dict(slug="information-security-engineer", grade="기사", eduRule="engineer-no-major",
                        schedule="연 2회 내외", scheduleUrl="https://www.cq.or.kr"),
    "빅데이터분석기사": dict(slug="bigdata-analysis-engineer", grade="기사", eduRule="engineer-no-major",
                        schedule="연 2회", scheduleUrl="https://www.dataq.or.kr/www/accept/schedule.do"),
    "검색광고마케터 1급 / GA4": dict(slug="search-ad-marketer-ga4", grade="민간", eduRule="open",
                        schedule="연 4회 / GA4 상시", scheduleUrl="https://www.ihd.or.kr"),
    "전자기사": dict(slug="electronics-engineer", grade="기사", eduRule="engineer",
                        schedule="연 3회", scheduleUrl=QNET_SCHEDULE),
    "전기기사": dict(slug="electrical-engineer", grade="기사", eduRule="engineer",
                        schedule="연 3회", scheduleUrl=QNET_SCHEDULE),
    "전기공사기사": dict(slug="electrical-construction-engineer", grade="기사", eduRule="engineer",
                        schedule="연 3회", scheduleUrl=QNET_SCHEDULE),
    "반도체커스텀레이아웃산업기사": dict(slug="semiconductor-custom-layout", grade="산업기사", eduRule="industrial",
                        schedule="회차별 시행(2026년 2회) · 큐넷 확인", scheduleUrl=QNET_SCHEDULE),
    "반도체설비보전기능사": dict(slug="semiconductor-equipment-maintenance", grade="기능사", eduRule="craft",
                        schedule="연 4회(정기)", scheduleUrl=QNET_SCHEDULE),
    "정보처리기사": dict(slug="information-processing-engineer", grade="기사", eduRule="engineer-no-major",
                        schedule="연 3회", scheduleUrl=QNET_SCHEDULE),
    "SQLD (SQL개발자)": dict(slug="sqld", grade="국가공인", eduRule="open",
                        schedule="연 4회", scheduleUrl="https://www.dataq.or.kr/www/accept/schedule.do"),
    "ADsP (데이터분석 준전문가)": dict(slug="adsp", grade="국가공인", eduRule="open",
                        schedule="연 4회", scheduleUrl="https://www.dataq.or.kr/www/accept/schedule.do"),
    "일반기계기사": dict(slug="general-mechanical-engineer", grade="기사", eduRule="engineer",
                        schedule="연 3회", scheduleUrl=QNET_SCHEDULE),
    "화공기사": dict(slug="chemical-engineer", grade="기사", eduRule="engineer",
                        schedule="연 3회", scheduleUrl=QNET_SCHEDULE),
    "위험물산업기사": dict(slug="hazardous-materials-industrial", grade="산업기사", eduRule="industrial",
                        schedule="연 3회", scheduleUrl=QNET_SCHEDULE),
    "산업안전기사": dict(slug="industrial-safety-engineer", grade="기사", eduRule="engineer",
                        schedule="연 3회", scheduleUrl=QNET_SCHEDULE),
    "품질경영기사": dict(slug="quality-management-engineer", grade="기사", eduRule="engineer",
                        schedule="연 3회", scheduleUrl=QNET_SCHEDULE),
    "건축기사": dict(slug="architectural-engineer", grade="기사", eduRule="engineer",
                        schedule="연 3회", scheduleUrl=QNET_SCHEDULE),
    "토목기사": dict(slug="civil-engineer", grade="기사", eduRule="engineer",
                        schedule="연 3회", scheduleUrl=QNET_SCHEDULE),
    "컴퓨터활용능력 1급": dict(slug="computer-literacy-1", grade="국가기술자격", eduRule="open",
                        schedule="상시 시험", scheduleUrl="https://license.korcham.net"),
    "한국사능력검정시험 1급": dict(slug="korean-history-1", grade="국가공인", eduRule="open",
                        schedule="연 4~5회", scheduleUrl="https://www.historyexam.go.kr"),
    "재경관리사": dict(slug="business-accounting-manager", grade="민간", eduRule="open",
                        schedule="연 6회", scheduleUrl="https://www.samilexam.com"),
    "국제무역사 1급": dict(slug="international-trade-1", grade="민간", eduRule="open",
                        schedule="연 2회", scheduleUrl="https://academy.kita.net"),
    "오픽(OPIc) / 토익스피킹": dict(slug="opic-toeic-speaking", grade="어학", eduRule="open",
                        schedule="상시 시험", scheduleUrl="https://www.opic.or.kr"),
    "GTQ 1급 (포토샵)": dict(slug="gtq-1-photoshop", grade="국가공인", eduRule="open",
                        schedule="매월 1회", scheduleUrl="https://license.kpc.or.kr"),
    "웹디자인개발기능사": dict(slug="web-design-development-craftsman", grade="기능사", eduRule="craft",
                        schedule="연 4회", scheduleUrl=QNET_SCHEDULE),
    "식품안전기사": dict(slug="food-safety-engineer", grade="기사", eduRule="engineer",
                        schedule="연 3회", scheduleUrl=QNET_SCHEDULE),
    "대기환경기사": dict(slug="air-environment-engineer", grade="기사", eduRule="engineer",
                        schedule="연 3회", scheduleUrl=QNET_SCHEDULE),
    "수질환경기사": dict(slug="water-quality-engineer", grade="기사", eduRule="engineer",
                        schedule="연 3회", scheduleUrl=QNET_SCHEDULE),
    "보건의료정보관리사 / BLS": dict(slug="health-medical-info-manager-bls", grade="국가전문자격·민간",
                        eduRule="custom", schedule="국시 연 1회 / BLS 수시",
                        scheduleUrl="https://www.kuksiwon.or.kr"),
    "사회복지사 1급": dict(slug="social-worker-1", grade="국가전문자격", eduRule="custom",
                        schedule="연 1회(1~2월)", scheduleUrl=QNET_SCHEDULE),
}

NEW_CERTS = {
    "반도체커스텀레이아웃산업기사": {
        "issuer": "한국산업인력공단(Q-Net)",
        "dept": "산업통상부",
        "prep": "2~3개월",
        "quick": False,
        "eligibility": "관련학과(반도체 레이아웃 설계 등) 2년제 이상 전문대 졸업(예정) 또는 4년제 2학년 수료(예정)자",
        "why": "반도체 회로도면을 실제 레이아웃으로 그리고 DRC·LVS 검증까지 수행하는 국가기술자격(산업기사)이에요. 설계·공정 직무 지원 시 회로와 레이아웃을 직접 다뤄 봤다는 증거가 됩니다.",
        "tip": "필기 3과목(반도체공학·반도체회로설계·집적회로설계)은 기출 반복이 효율적이고, 실기는 공개문제로 도면편집기 사용법과 LVS 오류 수정을 손에 익히는 게 핵심이에요.",
        "url": QNET_MAIN,
        "note": "구 ‘반도체설계산업기사’가 2026년 1월 1일부터 ‘반도체커스텀레이아웃산업기사’로 명칭이 바뀐 종목이에요(큐넷 종목코드 2175).",
        "stats": {"pilPass": 73, "pilExam": 181, "silPass": 41, "silExam": 48, "final": 41},
    },
    "반도체설비보전기능사": {
        "issuer": "한국산업인력공단(Q-Net)",
        "dept": "산업통상부",
        "prep": "1~2개월",
        "quick": True,
        "eligibility": "응시 제한 없음",
        "why": "반도체 장비의 설치·점검·보전 업무를 다루는 기능사로, 장비 엔지니어(CS/PM)와 팹 설비 직무에 바로 연결돼요. 응시 제한이 없어 1~3학년도 준비할 수 있습니다.",
        "tip": "필기는 반도체설비보전·운영 및 요소기술 2과목이지만 합격률이 낮은 편이라 기출 계산문제를 꼭 풀어보세요. 실기는 작업형이라 장비 점검 순서를 몸으로 익히는 게 중요해요.",
        "url": QNET_MAIN,
        "note": "2025년 큐넷 통계연보 기준 필기 응시 1,478명·실기 응시 750명으로 표본이 충분한 종목이에요.",
        "stats": {"pilPass": 323, "pilExam": 1478, "silPass": 616, "silExam": 750, "final": 616},
    },
    "전기공사기사": {
        "issuer": "한국산업인력공단(Q-Net)",
        "dept": "산업통상부",
        "prep": "4~5개월",
        "quick": False,
        "eligibility": "관련학과 4학년 재학·졸업(예정)자 또는 실무경력 등 기사 응시자격",
        "why": "전기설비 시공·감리 쪽 실무 자격으로, 반도체·디스플레이 팹의 수변전·전력 설비 시공과 공기업 전기직에서 함께 인정받아요.",
        "tip": "전기기사와 필기 과목이 크게 겹쳐(전기자기학·전력공학·회로이론 등) 전기기사와 같이 준비하면 효율이 좋아요.",
        "url": QNET_MAIN,
        "stats": {"pilPass": 6405, "pilExam": 11679, "silPass": 4648, "silExam": 7846, "final": 4648},
    },
    "대기환경기사": {
        "issuer": "한국산업인력공단(Q-Net)",
        "dept": "기후에너지환경부",
        "prep": "2~3개월",
        "quick": False,
        "eligibility": "관련학과 4학년 재학·졸업(예정)자 또는 실무경력 등 기사 응시자격",
        "why": "제조업 환경안전(EHS) 부서와 환경공단 등 공기업 취업의 핵심 자격이에요. 반도체·화학 공장 EHS 직무에서는 산업안전기사와 조합을 특히 선호해요.",
        "tip": "대기오염방지기술 계산문제 비중이 높고, 실기는 필답형이라 기출 계산 유형을 반복 정리하는 게 가장 빠릅니다.",
        "url": QNET_MAIN,
        "stats": {"pilPass": 3896, "pilExam": 9571, "silPass": 2096, "silExam": 7629, "final": 2096},
    },
    "수질환경기사": {
        "issuer": "한국산업인력공단(Q-Net)",
        "dept": "기후에너지환경부",
        "prep": "2~3개월",
        "quick": False,
        "eligibility": "관련학과 4학년 재학·졸업(예정)자 또는 실무경력 등 기사 응시자격",
        "why": "폐수·용수 처리 설비를 운영하는 제조업 EHS와 상하수도 공기업의 기본 자격이에요.",
        "tip": "대기환경기사와 과목이 일부 겹쳐 두 종목을 함께 준비하는 수험자가 많아요. 수질오염방지기술 계산을 먼저 잡으세요.",
        "url": QNET_MAIN,
        "stats": {"pilPass": 2781, "pilExam": 9570, "silPass": 1914, "silExam": 5370, "final": 1914},
    },
}

# 응시자격 문구 교정(검증한 기관 기준)
ELIGIBILITY_FIX = {
    "정보보안기사": "4년제 대학 졸업(예정)자 · 전공 무관 (KCA 기준 학과·직무분야 구분 없음)",
    "빅데이터분석기사": "4년제 대학 졸업(예정)자 · 전공 무관 (KDATA 기준)",
    "식품안전기사": "관련학과(식품공학·식품가공학 등) 4년제 재학·졸업(예정)자 또는 실무경력",
    "대기환경기사": "관련학과 4년제 재학·졸업(예정)자 또는 실무경력 등 기사 응시자격",
    "수질환경기사": "관련학과 4년제 재학·졸업(예정)자 또는 실무경력 등 기사 응시자격",
    "전자기사": "관련학과(전자공학·전자물리학·전자전기공학 등) 4학년 재학·졸업(예정)자 또는 실무경력",
}

# 폐지·개편 안내 문구
NOTE_ADD = {
    "정보처리기사": "2027년 1월 1일부터 필기 과목이 개편돼요(큐넷 공고).",
    "산업안전기사": "2027년 1월 1일부터 필기 과목이 개편돼요(큐넷 공고).",
    "건축기사": "2027년 1월 1일부터 필기 과목이 개편돼요(큐넷 공고).",
    "토목기사": "2028년 1월 1일부터 필기가 6과목에서 5과목으로 바뀌어요(수리학 및 수문학·상하수도공학이 수자원 및 상하수도공학으로 통합, 큐넷 공지 2026.10.08).",
    "식품안전기사": "2025년부터 ‘식품기사’에서 ‘식품안전기사’로 개편됐어요(큐넷 종목 안내).",
}


def load():
    with open(DATA_PATH, encoding="utf-8") as f:
        return json.load(f)


def main():
    data = load()
    with open(STATS_PATH, encoding="utf-8") as f:
        stats = json.load(f)

    certs = data["certs"]
    recs = data["major_recs"]

    # --- 1) 명칭 변경: 식품기사 -> 식품안전기사
    if "식품기사" in certs:
        certs["식품안전기사"] = certs.pop("식품기사")
        for key, items in recs.items():
            for it in items:
                if it["cert"] == "식품기사":
                    it["cert"] = "식품안전기사"

    # --- 2) 폐지 종목 삭제: 반도체설계기사
    certs.pop("반도체설계기사", None)
    for key, items in recs.items():
        recs[key] = [it for it in items if it["cert"] != "반도체설계기사"]

    # --- 3) 복합 종목 분리: 대기환경기사 / 수질환경기사
    combined = "대기환경기사 / 수질환경기사"
    if combined in certs:
        base = certs.pop(combined)
        for name, why_extra in (("대기환경기사", "대기"), ("수질환경기사", "수질")):
            cert = dict(base)
            cert.pop("passRate", None)
            certs[name] = cert
        for key, items in recs.items():
            for it in items:
                if it["cert"] == combined:
                    it["cert"] = "대기환경기사"
        # 수질환경기사도 같은 전공에 함께 추천
        for key, items in recs.items():
            for idx, it in enumerate(list(items)):
                if it["cert"] == "대기환경기사":
                    twin = dict(it)
                    twin["cert"] = "수질환경기사"
                    twin["note"] = it["note"].replace("환경·생태", "수질·환경")
                    # 이미 있으면 건너뜀
                    if not any(x["cert"] == "수질환경기사" for x in items):
                        items.insert(idx + 1, twin)

    # --- 4) 신규 종목 추가
    for name, cert in NEW_CERTS.items():
        certs[name] = cert

    # --- 5) 메타 채우기
    for name, meta in META.items():
        if name in certs:
            certs[name].update(meta)

    # --- 6) 합격률·추정치 정리 (근거 없는 추정치는 전부 삭제)
    for name, cert in certs.items():
        cert.pop("passRate", None)
        cert.pop("stats", None)
        if name in STATS_KEY:
            v = stats[STATS_KEY[name]]
            cert["stats"] = {
                "pilPass": v["pilPass"], "pilExam": v["pilExam"],
                "silPass": v["silPass"], "silExam": v["silExam"],
                "final": v["finalPass"],
            }
        cert.pop("rateSource", None)
    # 시험 성격상 합격률 개념이 없는 종목은 안내 문구로만 표시
    certs["오픽(OPIc) / 토익스피킹"]["examNote"] = "절대평가(등급제) — 합격률 개념이 없어요"
    certs["보건의료정보관리사 / BLS"]["examNote"] = "BLS는 이수형(합격 개념 없음) · 국시 합격률은 국시원 공지 확인"

    # --- 7) 응시자격 문구 교정 · 비고
    for name, txt in ELIGIBILITY_FIX.items():
        if name in certs:
            certs[name]["eligibility"] = txt
    for name, txt in NOTE_ADD.items():
        if name in certs:
            prev = certs[name].get("note")
            certs[name]["note"] = (prev + " " + txt).strip() if prev and txt not in prev else txt

    # --- 8) MAJOR_RECS 반도체 직무 재구성
    recs["semi"] = [
        {"cert": "전자기사", "prio": 1, "goals": ["major_corp", "mid_corp"], "note": "반도체·하드웨어 직무의 전공 기초를 증명하는 현행 기사"},
        {"cert": "반도체커스텀레이아웃산업기사", "prio": 1, "goals": ["major_corp", "mid_corp"], "note": "회로도면→레이아웃 설계·검증 실무를 직접 보여주는 반도체 특화 자격"},
        {"cert": "오픽(OPIc) / 토익스피킹", "prio": 1, "goals": ["major_corp", "mid_corp", "quick"], "note": "대기업 서류 필수 컷 · 중견기업 우대 어학 성적"},
        {"cert": "품질경영기사", "prio": 2, "goals": ["mid_corp", "major_corp"], "note": "공정·수율 데이터를 다루는 품질 직무로 확장할 때"},
        {"cert": "SQLD (SQL개발자)", "prio": 2, "goals": ["major_corp", "mid_corp", "quick"], "note": "공정 데이터·수율 분석 역량 어필"},
        {"cert": "ADsP (데이터분석 준전문가)", "prio": 3, "goals": ["mid_corp", "quick"], "note": "3~4주 단기 취득 · 데이터 스펙 보강"},
    ]
    recs["osat"] = [
        {"cert": "전자기사", "prio": 1, "goals": ["major_corp", "mid_corp"], "note": "테스트 장비·하드웨어 제어 이해도를 증명하는 현행 기사"},
        {"cert": "품질경영기사", "prio": 1, "goals": ["mid_corp", "major_corp"], "note": "후공정 수율·신뢰성·QA 직무에서 가장 선호"},
        {"cert": "오픽(OPIc) / 토익스피킹", "prio": 1, "goals": ["major_corp", "mid_corp", "quick"], "note": "앰코·스태츠칩팩 등 외국계/대기업 서류 필수"},
        {"cert": "반도체커스텀레이아웃산업기사", "prio": 2, "goals": ["major_corp", "mid_corp"], "note": "집적회로 레이아웃 설계·검증과 맞닿는 자격으로 설계 직무 이해도 보강"},
        {"cert": "반도체설비보전기능사", "prio": 2, "goals": ["mid_corp", "quick"], "note": "반도체 장비 점검·보전 실무를 다루는 기능사 자격"},
        {"cert": "SQLD (SQL개발자)", "prio": 2, "goals": ["mid_corp", "major_corp", "quick"], "note": "공정/테스트 데이터 추출·수율 분석 실무 어필"},
        {"cert": "ADsP (데이터분석 준전문가)", "prio": 3, "goals": ["mid_corp", "quick"], "note": "3~4주 단기 · 공정 데이터 분석 역량 보강"},
    ]
    recs["semi_equip"] = [
        {"cert": "전자기사", "prio": 1, "goals": ["major_corp", "mid_corp"], "note": "장비 제어·전장 회로 이해 필수"},
        {"cert": "일반기계기사", "prio": 1, "goals": ["major_corp", "mid_corp"], "note": "장비 기구부·진공·배관 설계/유지보수 핵심"},
        {"cert": "반도체설비보전기능사", "prio": 1, "goals": ["mid_corp", "major_corp", "quick"], "note": "장비 점검·보전 실무를 가장 직접적으로 보여주는 자격"},
        {"cert": "전기기사", "prio": 2, "goals": ["major_corp", "mid_corp"], "note": "장비 전원·수배전 설비 이해와 안전관리"},
        {"cert": "산업안전기사", "prio": 2, "goals": ["mid_corp", "major_corp"], "note": "팹(Fab) 내 장비 셋업·안전 작업 우대"},
        {"cert": "오픽(OPIc) / 토익스피킹", "prio": 2, "goals": ["major_corp", "mid_corp", "quick"], "note": "외국계 장비사(ASML·AMAT 등) 필수 어학"},
    ]
    recs["elec"] = [
        {"cert": "전기기사", "prio": 1, "goals": ["major_corp", "mid_corp", "public"], "note": "한전·발전사·대기업 설비 최상위 자격"},
        {"cert": "전기공사기사", "prio": 2, "goals": ["major_corp", "mid_corp"], "note": "수변전·전력 설비 시공·감리 실무 보강"},
        {"cert": "산업안전기사", "prio": 2, "goals": ["mid_corp", "major_corp", "public"], "note": "전기+안전 조합으로 현장 채용 최우대"},
        {"cert": "한국사능력검정시험 1급", "prio": 2, "goals": ["public", "quick"], "note": "전력 공기업 서류 가산점 필수"},
        {"cert": "컴퓨터활용능력 1급", "prio": 3, "goals": ["public", "quick"], "note": "공기업 추가 가산점"},
        {"cert": "오픽(OPIc) / 토익스피킹", "prio": 3, "goals": ["major_corp", "quick"], "note": "대기업 설비·기술직 서류 기준"},
    ]
    for key, items in recs.items():
        for it in items:
            it.setdefault("goals", ["major_corp"])

    # --- 9) 매핑 테이블
    data["ncs_to_major"] = {
        "정보통신": "cs",
        "전기·전자": "elec",
        "기계": "mech",
        "재료": "chem",
        "화학·바이오": "chem",
        "환경·에너지·안전": "safety",
        "건설": "arch",
        "경영·회계·사무": "biz",
        "금융·보험": "fin",
        "영업판매": "sales_b2b",
        "운전·운송": "trade",
        "문화·예술·디자인·방송": "design",
        "보건·의료": "med",
        "식품가공": "bio",
        "이용·숙박·여행·오락·스포츠": "hotel",
        "사회복지·종교": "edu_welfare",
        "교육·자연·사회과학": "public",
        "농림어업": "agri_vet",
        "법률·경찰·소방·교도·국방": "law_ip",
        "섬유·의복": "chem",
        "음식서비스": "hotel",
    }
    data["sqf_keyword_rules"] = [
        ["반도체", "semi"],
        ["장비|설비보전", "semi_equip"],
        ["데이터|인공지능|AI|빅데이터|디지털트윈|VR|AR", "data_ai"],
        ["보안|정보보호|시스템구축|IT아키텍", "sec"],
        ["게임", "game_dev"],
        ["항공", "aero"],
        ["부동산", "realty"],
        ["에너지|신재생", "energy_nuclear"],
        ["바이오|의약|화장품", "bio"],
        ["IT품질|SW품질", "cs"],
        ["품질", "qa_prod"],
        ["생산관리", "qa_prod"],
        ["물류|구매|자재|무역|유통", "trade"],
        ["마케팅|홍보|광고", "mkt"],
        ["인사|노무|채용|헤드헌팅|인적자원|직업상담", "hr"],
        ["패션", "design"],
        ["전시|카지노|컨벤션|여행|숙박|조리|식음료", "hotel"],
        ["안전", "safety"],
        ["전기", "elec"],
        ["전자", "semi"],
        ["로봇|자동차|선박", "mech"],
        ["디자인", "design"],
    ]
    data["major_fallback"] = "public"
    data["legal_line"] = LEGAL_LINE
    data["qnet_stats_title"] = "2025 큐넷 국가기술자격통계연보"
    data["qnet_schedule_url"] = QNET_SCHEDULE

    # QNET_2025 (카드·상세에서 쓰는 공식 통계 맵)
    qnet = {}
    for name, cert in certs.items():
        st = cert.get("stats")
        if not st:
            continue
        qnet[name] = {
            "p": round(st["pilPass"] / st["pilExam"] * 100, 1),
            "s": round(st["silPass"] / st["silExam"] * 100, 1),
            "f": st["final"],
            "pe": st["pilExam"],
            "se": st["silExam"],
        }
    data["qnet_2025"] = qnet
    data["version"] = 2
    data["source_notes"] = {
        "qnet_stats": "qnet_stats_2025.json (2025년 시행 회차 기준 국가기술자격 통계)",
        "qnet_verify": "2026-12-02 큐넷 종목별 상세정보(crf005)에서 현행 종목명·등급·시행기관 확인",
        "abolished": "반도체설계기사: 큐넷 종목 검색 결과 없음(폐지) — 2022년 폐지 종목",
        "renamed": [
            "반도체설계산업기사 → 반도체커스텀레이아웃산업기사(2026-01-01, jmCd 2175)",
            "식품기사 → 식품안전기사(2025년 개편, 큐넷 종목 안내 문구)",
        ],
        "no_stats": "큐넷 통계연보에 없는 종목(민간·국가공인·국가전문자격 등)은 합격률 수치를 표시하지 않음",
    }

    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print("certs:", len(certs), "recs:", len(recs), "qnet:", len(qnet))
    print("slugs duplicated?", len({c["slug"] for c in certs.values()}) == len(certs))


if __name__ == "__main__":
    main()
