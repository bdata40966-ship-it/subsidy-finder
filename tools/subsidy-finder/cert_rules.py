"""자격증 데이터 규칙(파이썬 쪽) — JS 모듈과 같은 기준을 씁니다.

MIN_SAMPLE / SHORT_TERM_MAX_WEEKS 는 cert_data.json 의 constants 에서 읽습니다.
(웹 페이지 JS는 이 값을 그대로 주입받아 쓰므로 기준이 한 곳에 있습니다.)
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))

with open(os.path.join(HERE, "cert_data.json"), encoding="utf-8") as _f:
    DATA = json.load(_f)

MIN_SAMPLE = DATA["constants"]["MIN_SAMPLE"]
SHORT_TERM_MAX_WEEKS = DATA["constants"]["SHORT_TERM_MAX_WEEKS"]
AS_OF = DATA["constants"]["asOf"]

SAMPLE_HIDDEN_TEXT = "응시자 적어 통계 참고 어려움"

_EDU_SHORT = {
    "open": "응시 제한 없음",
    "craft": "응시 제한 없음(기능사)",
    "engineer": "4년제 관련학과 졸업(예정) 등",
    "engineer-no-major": "4년제 졸업(예정) · 전공 무관",
    "industrial": "2년제 관련학과·4년제 2학년 수료 등",
    "custom": "기관별 요건 확인",
}


def parse_prep_weeks(prep):
    """'2~3개월' → (8, 12), '2~4주' → (2, 4). 해석 불가면 None. (JS parsePrepWeeks와 같은 규칙)"""
    if not isinstance(prep, str):
        return None
    s = re.sub(r"\s", "", prep)
    m = re.match(r"^(\d+(?:\.\d+)?)(?:~(\d+(?:\.\d+)?))?(개월|주|일)$", s)
    if not m:
        return None
    unit = m.group(3)

    def to_weeks(n):
        return n * 4 if unit == "개월" else (n if unit == "주" else n / 7)

    lo = to_weeks(float(m.group(1)))
    hi = to_weeks(float(m.group(2) or m.group(1)))
    return (round(lo, 1), round(hi, 1))


def is_short_term(cert_name):
    w = parse_prep_weeks(DATA["certs"].get(cert_name, {}).get("prep"))
    return bool(w and w[1] <= SHORT_TERM_MAX_WEEKS)


def prep_weeks_text(cert_name):
    w = parse_prep_weeks(DATA["certs"].get(cert_name, {}).get("prep"))
    if not w:
        return None

    def f(n):
        return str(int(n)) if float(n).is_integer() else f"{n:g}"

    return f"{f(w[0])}주" if w[0] == w[1] else f"{f(w[0])}~{f(w[1])}주"


def rate_parts(cert_name):
    """{'p': (rate, applicants, shown), 's': (...), 'final': n} 또는 None.

    단일 시험(mode='single') 종목은 'single' 키로 한 줄만 돌려주고,
    's'는 (None, 0, False)라서 호출쪽에서 실기 표기를 건너뭤니다.
    """
    q = DATA["qnet_2025"].get(cert_name)
    if not q:
        return None

    def part(rate, applicants):
        return (rate, applicants, isinstance(applicants, (int, float)) and applicants >= MIN_SAMPLE)

    meta = {"tag": q.get("tag", "2025 큐넷"), "src": q.get("src", "")}
    if q.get("mode") == "single":
        p = part(q["p"], q["pe"])
        return dict(meta, mode="single", single=p, p=p, s=(None, 0, False), final=q["f"])
    p = part(q["p"], q["pe"])
    s = part(q["s"], q["se"])
    return dict(meta, mode="two", p=p, s=s, final=q["f"])


def rate_summary(cert_name):
    """표(table)·카드용 한 줄 합격률. 표본 미달 구분은 수치 없이 문구만."""
    r = rate_parts(cert_name)
    if not r:
        note = DATA["certs"][cert_name].get("examNote")
        return note if note else "공식 통계 미확인"
    if r["mode"] == "single":
        rate, applicants, ok = r["single"]
        if ok:
            return f"합격률 {rate}% · 응시 {applicants:,}명 ({r['tag']})"
        return f"{SAMPLE_HIDDEN_TEXT} (응시자 {MIN_SAMPLE}명 미만)"
    shown = []
    hidden = []
    for label, key in (("필기", "p"), ("실기", "s")):
        rate, _, ok = r[key]
        (shown if ok else hidden).append(f"{label} {rate}%" if ok else label)
    if shown and hidden:
        return " · ".join(shown) + f" · {('/'.join(hidden))} {SAMPLE_HIDDEN_TEXT}"
    if shown:
        return " · ".join(shown) + f" ({r['tag']})"
    return f"{SAMPLE_HIDDEN_TEXT} (응시자 {MIN_SAMPLE}명 미만)"


def eligibility_short(c):
    return _EDU_SHORT.get(c.get("eduRule") or "custom", "기관별 요건 확인")


def fee_text(c):
    fee = c.get("fee")
    return f"{fee['total']:,}원" if fee else "기관 확인"


def fee_detail(c):
    fee = c.get("fee")
    if not fee:
        return ""
    return f"{fee['total']:,}원 ({fee['parts']}, {fee['asOf']} 확인)"


def next_window_text(c):
    nw = c.get("nextWindow")
    if not nw:
        return ""
    if nw.get("mode") == "rolling":
        return nw.get("text", "")
    end = nw.get("end")
    if not end or end < AS_OF:
        return ""
    return f"{nw.get('label', '')} {nw['start'][5:7]}.{nw['start'][8:10]}~{nw['end'][5:7]}.{nw['end'][8:10]} 접수"


def eligibility_verdict(c, edu):
    """JS eligibilityVerdict와 같은 규칙. '가능'은 확실할 때만."""
    if not edu:
        return None
    rule = c.get("eduRule") or "custom"
    if rule in ("open", "craft"):
        return {"ok": True, "text": "내 조건: 응시 가능 ✓", "why": "응시 제한이 없는 종목이에요"}
    if rule == "engineer-no-major":
        if edu == "univ_4":
            return {"ok": True, "text": "내 조건: 응시 가능 ✓", "why": "4년제 졸업(예정)이면 전공과 무관하게 응시할 수 있어요"}
        return {"ok": False, "text": "응시 요건 확인 필요", "why": "4년제 졸업(예정) 또는 그에 준하는 경력이 필요해요"}
    if rule == "engineer":
        return {"ok": False, "text": "응시 요건 확인 필요", "why": "관련학과 이수 여부를 기관 기준으로 확인해야 해요"}
    if rule == "industrial":
        return {"ok": False, "text": "응시 요건 확인 필요", "why": "관련학과·수료 학년 요건을 확인해야 해요"}
    return {"ok": False, "text": "응시 요건 확인 필요", "why": "주관기관 응시자격을 직접 확인해야 해요"}


def build_roadmap(items, edu, limit=4):
    """정렬 규칙: ① 준비 기간 짧은 것 ② 응시자격 열린 것 ③ 추천 순위 높은 것.

    대상은 1순위 핵심 자격을 먼저 보고, 1순위가 2개 미만이면 2·3순위까지 넓힙니다.
    대안 자격(오픽·토익스피킹)은 앞에 나온 하나만 경로에 넣습니다. (JS buildRoadmap과 같은 규칙)
    """
    valid = [it for it in items if it["cert"] in DATA["certs"]]
    alt_groups = [{"오픽(OPIc)", "토익스피킹(TOEIC Speaking)"}]

    def alt_key(cert):
        for i, g in enumerate(alt_groups):
            if cert in g:
                return i
        return None

    def key_of(it, idx):
        w = parse_prep_weeks(DATA["certs"][it["cert"]].get("prep"))
        v = eligibility_verdict(DATA["certs"][it["cert"]], edu)
        return (w[1] if w else 9999, 0 if (v is None or v["ok"]) else 1, it["prio"], idx, it)

    def pick(cands):
        used = set()
        out = []
        for *_k, it in sorted((key_of(it, i) for i, it in enumerate(cands))):
            k = alt_key(it["cert"])
            if k is not None:
                if k in used:
                    continue
                used.add(k)
            out.append(it)
        return out

    pool = [it for it in valid if it["prio"] == 1]
    if len(pool) < 2:
        pool = valid
    steps = pick(pool)
    if len(steps) < 2:
        steps = pick(valid)
    return steps[:limit]
