"""cert_data.json 에 2026-12-02 보강분(공식 응시료·공식 합격률·반도체 추천)을 반영합니다.

원칙
  - 1차 공식 출처(주관기관 안내·국가승인통계·민간자격정보서비스)에서 확인한 수치만 넣습니다.
  - 확인하지 못한 종목은 비워 둡니다(추측 금지).
  - 한 번만 실행하는 패치 스크립트입니다. 다시 실행해도 같은 결과가 나오도록(멱등) 씁니다.

실행: cd work-cert-v3 && python3 apply_official_stats.py
백업: work-cert-v3/backup-before/cert_data.2026-12-02.json
"""
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SITE = os.path.join(ROOT, "subsidy-finder")
DATA_PATH = os.path.join(SITE, "cert_data.json")
BACKUP = os.path.join(HERE, "backup-before", "cert_data.2026-12-02.json")

sys.path.insert(0, os.path.join(ROOT, "work-cert-v2"))
from overlay_meta import FEE  # noqa: E402

AS_OF = "2026-12-02"

# ---- 합격률: 주관기관 공식 통계 (2025년 시행 회차 기준) --------------------
# mode: two = 필기·실기 2단계 / single = 단일 시험
# qnet_2025 항목: p(필기 합격률), pe(필기 응시), s(실기 합격률), se(실기 응시), f(최종 취득)
STATS = {
    "물류관리사": dict(
        mode="single", p=33.4, pe=7948, pp=2653, s=None, se=None, sp=None, f=2653,
        tag="2025 큐넷",
        src="큐넷 물류관리사 자격시험 통계 현황(2021~2025), 제29회(2025.7.26 시행)",
        note="단일 필기시험으로 합격이 결정되는 국가전문자격입니다.",
    ),
    "정보보안기사": dict(
        mode="two", p=38.2, pe=7899, pp=3019, s=23.6, se=4832, sp=1139, f=1139,
        tag="2025 KCA",
        src="한국방송통신전파진흥원(KCA) 자격검정통계 종목별 필·실기시험 현황(2025년)",
        note="국가기술자격 기사 중 시행기관이 KCA인 종목입니다.",
    ),
    "빅데이터분석기사": dict(
        mode="two", p=52.8, pe=16538, pp=8724, s=62.4, se=9370, sp=5844, f=5844,
        tag="2025 큐넷",
        src="2026 국가기술자격 통계연보(2025년 실적) · 국가통계포털 종목별 시험현황",
        note="필기 합격 후 응시자격 서류심사를 거쳐 실기에 응시합니다.",
    ),
    "컴퓨터활용능력 1급": dict(
        mode="two", p=26.9, pe=151464, pp=40760, s=8.8, se=161799, sp=14270, f=14270,
        tag="2025 큐넷",
        src="2026 국가기술자격 통계연보(2025년 실적) · 대한상공회의소 시행",
        note="상시검정이라 같은 사람이 여러 번 응시할 수 있어 응시 건 기준 비율입니다.",
    ),
    "한국사능력검정시험 1급": dict(
        mode="single", p=17.3, pe=61119, pp=10558, s=None, se=None, sp=None, f=10558,
        tag="2025 국사편찬위",
        src="국사편찬위원회 제76회 한국사능력검정시험 결과(2025.10.18 시행, 심화 응시자·1급 합격자)",
        note="심화 시험 응시자 가운데 1급 합격자 비율입니다(2·3급 합격자 제외).",
    ),
    "SQLD (SQL개발자)": dict(
        mode="single", p=41.7, pe=62664, pp=26121, s=None, se=None, sp=None, f=26121,
        tag="2025 민간자격정보",
        src="민간자격정보서비스 자격취득현황(KDATA SQL 개발자, 2025년 4회 합산)",
        note="민간자격정보서비스는 발급기관이 직접 입력한 값입니다.",
    ),
    "ADsP (데이터분석 준전문가)": dict(
        mode="single", p=67.3, pe=72708, pp=48900, s=None, se=None, sp=None, f=48900,
        tag="2025 민간자격정보",
        src="민간자격정보서비스 자격취득현황(KDATA 데이터분석 준전문가, 2025년 4회 합산)",
        note="민간자격정보서비스는 발급기관이 직접 입력한 값입니다.",
    ),
    "재경관리사": dict(
        mode="single", p=24.8, pe=24624, pp=6117, s=None, se=None, sp=None, f=6117,
        tag="2025 민간자격정보",
        src="민간자격정보서비스 자격취득현황(삼일회계법인 재경관리사, 2025년 8회 합산)",
        note="세 과목 각 70점 이상이어야 합격합니다.",
    ),
    "GTQ 1급 (포토샵)": dict(
        mode="single", p=66.7, pe=38185, pp=25478, s=None, se=None, sp=None, f=25478,
        tag="2025 민간자격정보",
        src="민간자격정보서비스 자격취득현황(한국생산성본부 GTQ 1급, 2025년 12회 합산)",
        note="필기 없이 실기만 보는 단일 시험입니다.",
    ),
    "국제무역사 1급": dict(
        mode="single", p=28.8, pe=10918, pp=3144, s=None, se=None, sp=None, f=3144,
        tag="2025 민간자격정보",
        src="민간자격정보서비스 자격취득현황(한국무역협회 국제무역사, 2025년 합산)",
        note="민간자격정보서비스는 발급기관이 직접 입력한 값입니다.",
    ),
    "검색광고마케터 1급 / GA4": dict(
        mode="single", p=50.9, pe=3285, pp=1673, s=None, se=None, sp=None, f=1673,
        tag="2025 민간자격정보",
        src="민간자격정보서비스 자격취득현황(한국정보통신진흥협회 검색광고마케터, 2025년 합산)",
        note="1급 단일 시험입니다(민간등록자격).",
    ),
    "보건의료정보관리사 / BLS": dict(
        mode="single", p=57.3, pe=2075, pp=1190, s=None, se=None, sp=None, f=1190,
        tag="2025 국시원",
        src="한국보건의료인국가시험원 제42회 보건의료정보관리사 국가시험(2025.12.6 시행) 결과",
        note="국가시험 단일 필기로 합격이 결정됩니다.",
    ),
    "사회복지사 1급": dict(
        mode="single", p=38.9, pe=25305, pp=9830, s=None, se=None, sp=None, f=9830,
        tag="2025 큐넷",
        src="큐넷 사회복지사 1급 통계자료(~2026), 제23회(2025.1.11 시행)",
        note="제24회(2026.1.17)는 응시 24,783명·합격 9,192명(37.1%)입니다.",
    ),
}

SEMI_ADD = {
    "cert": "산업안전기사",
    "prio": 3,
    "goals": ["major_corp", "mid_corp"],
    "note": "팹 안전관리자 선임·설비 셋업 안전 업무로 넓힐 때",
    "rankReason": "팹은 안전관리자 선임 대상 사업장이라 공정·설비 안전(EHS)으로 넓힐 때 가산이 돼요.",
}


def main():
    with open(DATA_PATH, encoding="utf-8") as f:
        data = json.load(f)

    os.makedirs(os.path.dirname(BACKUP), exist_ok=True)
    if not os.path.exists(BACKUP):
        shutil.copyfile(DATA_PATH, BACKUP)

    certs = data["certs"]
    qnet = data["qnet_2025"]

    # 1) 응시료
    added_fee = []
    for name, spec in FEE.items():
        c = certs.get(name)
        if not c:
            continue
        if "fee" in c:
            continue
        c["fee"] = {
            "total": spec["total"],
            "parts": spec["parts"],
            "src": spec["src"],
            "code": spec.get("code", ""),
            "asOf": AS_OF,
        }
        added_fee.append(name)

    # 2) 합격률 (cert_data.json + qnet_2025 동기화)
    added_stats = []
    for name, s in STATS.items():
        c = certs.get(name)
        if not c:
            raise SystemExit("없는 자격증: %s" % name)
        q = dict(p=s["p"], pe=s["pe"], s=s["s"], se=s["se"], f=s["f"],
                 mode=s["mode"], year=2025, tag=s["tag"], src=s["src"])
        if qnet.get(name) == q:
            continue
        qnet[name] = q
        c["stats"] = {
            "mode": s["mode"],
            "pilPass": s["pp"],
            "pilExam": s["pe"],
            "silPass": s["sp"],
            "silExam": s["se"],
            "final": s["f"],
            "year": 2025,
            "src": s["src"],
            "note": s["note"],
        }
        added_stats.append(name)

    # 3) 반도체(semi) 추천 목록에 산업안전기사 추가
    recs = data["major_recs"]["semi"]
    if not any(it["cert"] == SEMI_ADD["cert"] for it in recs):
        recs.append(dict(SEMI_ADD))
        added_semi = True
    else:
        added_semi = False

    # 4) 출처 메모 갱신
    notes = data.setdefault("source_notes", {})
    notes["fee"] = ("응시료는 2026-12-02 기준 각 주관기관 공식 안내(큐넷·KCA·KDATA·대한상공회의소·"
                    "국사편찬위원회·국시원·삼일회계법인·한국무역협회·한국생산성본부·KAIT·금융연수원·"
                    "한국재무설계협회)에서 확인한 1회 응시료입니다. 확인하지 못한 종목은 표시하지 않습니다.")
    notes["stats_2025"] = ("합격률·응시자 수는 2025년 시행 회차 기준 1차 공식 자료입니다. 국가기술자격은 "
                           "국가기술자격 통계연보(큐넷)·KCA, 그 밖의 자격은 주관기관 발표와 민간자격정보서비스 "
                           "자격취득현황을 씁니다. 단일 시험 종목은 필기·실기 구분 없이 한 줄로 표시합니다.")
    notes["national_usage"] = ("전국 채용공고 활용 통계는 고용노동부·한국산업인력공단 「채용시장에서의 "
                               "국가기술자격 활용도」(2024-11-27 발표, 2023년 고용24 채용공고 1,674,560건 분석)를 "
                               "그대로 옮겼습니다. 직무별 표본과 모수가 달라 순위 계산에는 쓰지 않고 참고로만 표시합니다.")

    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print("cert_data.json 갱신")
    print("  응시료 추가: %d종목 %s" % (len(added_fee), added_fee))
    print("  합격률 추가: %d종목 %s" % (len(added_stats), added_stats))
    print("  semi 추천에 산업안전기사 추가: %s" % added_semi)
    print("  응시료 보유 종목: %d / %d" % (sum(1 for c in certs.values() if "fee" in c), len(certs)))
    print("  합격률 보유 종목: %d / %d" % (sum(1 for c in certs.values() if c.get("stats")), len(certs)))


if __name__ == "__main__":
    main()
