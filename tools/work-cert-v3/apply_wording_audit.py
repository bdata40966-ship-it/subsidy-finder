"""문구 근거 검수(2026-12-02) 반영 — 근거 없는 빈도·우대·가산점 표현을 1차 자료로 확인되는 서술로 바꿉니다.

바꾸는 곳
  · cert_data.json            major_recs[].note · certs[].why · certs[].tip  (구조적으로 교체, 옛 문구가 정확히 일치해야 함)
  · cert.html · index.html    내장 MAJOR_RECS note · CERTS why · tip 와 '평균 준비' 표기 → '예상 준비(편집 기준)'
  · subsidy.html              숨은 옛 자격증 화면의 같은 문구(일치하는 것만, 개수만 보고)

목록은 wording_audit.json (피클ai 검수 문서를 바탕으로 사람이 확정한 대체 문구) 입니다.
여러 번 돌려도 결과가 같습니다(이미 바뀐 항목은 건너뜀).

실행 순서(자격증 사이트 생성 파이프라인)
  build_cert_v3.py → apply_wording_audit.py → build_method_page.py → generate_cert_pages.py
실행: cd work-cert-v3 && python3 apply_wording_audit.py
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(os.path.dirname(HERE), "subsidy-finder")

AUDIT = json.load(open(os.path.join(HERE, "wording_audit.json"), encoding="utf-8"))

GENERATED_FROM_NEW = "10초컷 자격증 데이터 (편집 기준, 2026-12-02)"

LABEL_PAIRS = [
    ("· 평균 준비 ${c.prep}`", "· 예상 준비 ${c.prep}(편집 기준)`"),
    ("편집 기준 평균 준비 기간 ", "편집 기준 예상 준비 기간 "),
]


def read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def write(path, s):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(s)


def update_data():
    path = os.path.join(SITE, "cert_data.json")
    d = json.loads(read(path))
    done = skipped = 0
    for n in AUDIT["notes"]:
        recs = [r for r in d["major_recs"][n["major"]] if r["cert"] == n["cert"]]
        assert len(recs) == 1, ("note target", n["major"], n["cert"], len(recs))
        r = recs[0]
        if r["note"] == n["new"]:
            skipped += 1
        else:
            assert r["note"] == n["old"], ("note old mismatch", n["major"], n["cert"], r["note"])
            r["note"] = n["new"]
            done += 1
    for key in ("why", "tip"):
        for w in AUDIT[key]:
            c = d["certs"][w["cert"]]
            if c[key] == w["new"]:
                skipped += 1
            else:
                assert c[key] == w["old"], (key + " old mismatch", w["cert"], c[key])
                c[key] = w["new"]
                done += 1
    d["generated_from"] = GENERATED_FROM_NEW
    write(path, json.dumps(d, indent=2, ensure_ascii=False) + "\n")
    print("cert_data.json: changed %d, already new %d" % (done, skipped))


def update_embedded(name):
    """cert.html · index.html 안에 내장된 데이터(note · why · tip)와 라벨을 바꿉니다."""
    path = os.path.join(SITE, name)
    s = read(path)
    lines = s.split("\n")

    note_map = {(n["major"], n["cert"]): n for n in AUDIT["notes"]}
    text_maps = {
        "why": {w["old"]: w["new"] for w in AUDIT["why"]},
        "tip": {w["old"]: w["new"] for w in AUDIT["tip"]},
    }
    new_values = {k: set(v.values()) for k, v in text_maps.items()}

    in_recs = False
    major = cert = None
    counts = {"note": 0, "why": 0, "tip": 0}
    already = {"note": 0, "why": 0, "tip": 0}
    for i, line in enumerate(lines):
        if line.startswith("const MAJOR_RECS = {"):
            in_recs = True
            continue
        if in_recs and line == "};":
            in_recs = False
        if in_recs:
            m = re.match(r"^  ([a-z_0-9]+): \[$", line)
            if m:
                major = m.group(1)
                continue
            m = re.match(r'^\s+cert: "(.*)",$', line)
            if m:
                cert = m.group(1)
                continue
            m = re.match(r'^(\s+)note: "(.*)"(,?)$', line)
            if m and (major, cert) in note_map:
                n = note_map[(major, cert)]
                if m.group(2) == n["old"]:
                    lines[i] = '%snote: "%s"%s' % (m.group(1), n["new"], m.group(3))
                    counts["note"] += 1
                elif m.group(2) == n["new"]:
                    already["note"] += 1
                else:
                    raise AssertionError((name, "note mismatch", major, cert, m.group(2)))
                continue
        for key in ("why", "tip"):
            m = re.match(r'^(\s+)%s: "(.*)",$' % key, line)
            if m:
                old = m.group(2)
                if old in text_maps[key]:
                    lines[i] = '%s%s: "%s",' % (m.group(1), key, text_maps[key][old])
                    counts[key] += 1
                elif old in new_values[key]:
                    already[key] += 1
    s = "\n".join(lines)
    labels = 0
    for old, new in LABEL_PAIRS:
        labels += s.count(old)
        s = s.replace(old, new)
    write(path, s)
    print("%s: note %d · why %d · tip %d · label %d (이미 반영: %s)" % (name, counts["note"], counts["why"], counts["tip"], labels, already))
    return counts


def update_subsidy_copy():
    """subsidy.html 의 숨은 옛 자격증 화면 — 문구가 이미 달라진 부분이 많아, 일치하는 것만 바꾸고 개수를 보고합니다."""
    path = os.path.join(SITE, "subsidy.html")
    s = read(path)
    hits = 0
    for key in ("notes", "why", "tip"):
        for w in AUDIT[key]:
            pat = re.compile(r"(['\"])" + re.escape(w["old"]) + r"\1")
            s, n = pat.subn(lambda m: m.group(1) + w["new"] + m.group(1), s)
            hits += n
    labels = 0
    for old, new in LABEL_PAIRS:
        labels += s.count(old)
        s = s.replace(old, new)
    write(path, s)
    print("subsidy.html (옛 화면): 문구 %d건 · 라벨 %d건 일치" % (hits, labels))


def main():
    update_data()
    for name in ("cert.html", "index.html"):
        update_embedded(name)
    update_subsidy_copy()


if __name__ == "__main__":
    main()
