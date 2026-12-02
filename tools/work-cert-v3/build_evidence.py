"""CSV → ranking_evidence.json 변환 + 검증 (자격증 순위 근거 데이터).

사용 예
    python3 build_evidence.py                    # 기본 경로로 CSV → JSON
    python3 build_evidence.py --csv my.csv --out ../subsidy-finder/ranking_evidence.json
    python3 build_evidence.py --check             # 배포용 JSON만 검증(생성 없음)
    python3 build_evidence.py --check --allow-test  # 테스트 픽스처 JSON 검증

검증 규칙 (하나라도 어기면 행 번호와 사유를 출력하고 exit 1, 파일은 쓰지 않습니다)
    1. mentionRequired + mentionPreferred <= sampleSize
    2. sampleSize >= 0, mentionRequired >= 0, mentionPreferred >= 0 (정수)
    3. legalRequirement=true 이면 legalNote 필수
    4. collectedAt 은 YYYY-MM (01~12월)
    5. certId 는 cert_data.json 의 자격증 slug, jobId 는 직무 id 와 일치해야 함
    6. relevance in (high, mid, low), targetGroup in (all, large, mid, public)
    7. 같은 (jobId, certId, targetGroup) 조합 중복 금지
    8. 표본도 없고(sampleSize=0) 법령 근거도 아니면 근거로 쓸 수 없음
    9. source 필수. '예시'·'테스트'가 들어간 출처는 --allow-test 없이는 거부
       (실제로 집계하지 않은 표본이 배포 데이터로 들어가는 것을 막기 위한 장치)
"""
import argparse
import csv
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(os.path.dirname(HERE), "subsidy-finder")

CSV_DEFAULT = os.path.join(HERE, "ranking-evidence-template.csv")
JSON_DEFAULT = os.path.join(SITE, "ranking_evidence.json")

FIELDS = [
    "jobId", "certId", "sampleSize", "mentionRequired", "mentionPreferred",
    "relevance", "legalRequirement", "legalNote", "targetGroup", "collectedAt",
    "source", "note",
]

RELEVANCE = {"high", "mid", "low"}
TARGET_GROUPS = {"all", "large", "mid", "public"}
MONTH_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
TRUE_WORDS = {"true", "y", "yes", "1", "예", "네"}
FALSE_WORDS = {"false", "n", "no", "0", "아니오", "아니요", ""}


def load_cert_data(site=SITE):
    with open(os.path.join(site, "cert_data.json"), encoding="utf-8") as f:
        return json.load(f)


def _as_int(value):
    if isinstance(value, bool):
        raise ValueError("정수가 아닙니다")
    if isinstance(value, int):
        return value
    s = str(value).strip()
    if not re.fullmatch(r"-?\d+", s):
        raise ValueError("정수가 아닙니다: %r" % (value,))
    return int(s)


def _as_bool(value):
    s = str(value).strip().lower()
    if s in TRUE_WORDS:
        return True
    if s in FALSE_WORDS:
        return False
    raise ValueError("true/false 로 읽을 수 없습니다: %r" % (value,))


def normalize_entry(raw):
    """CSV/JSON 한 행을 표준 dict 로 바꿉니다. 형식 오류는 ValueError."""
    e = {
        "jobId": str(raw.get("jobId", "")).strip(),
        "certId": str(raw.get("certId", "")).strip(),
        "sampleSize": _as_int(raw.get("sampleSize", "")),
        "mentionRequired": _as_int(raw.get("mentionRequired", "")),
        "mentionPreferred": _as_int(raw.get("mentionPreferred", "")),
        "relevance": str(raw.get("relevance", "")).strip(),
        "legalRequirement": _as_bool(raw.get("legalRequirement", "")),
        "legalNote": str(raw.get("legalNote", "")).strip(),
        "targetGroup": str(raw.get("targetGroup", "")).strip(),
        "collectedAt": str(raw.get("collectedAt", "")).strip(),
        "source": str(raw.get("source", "")).strip(),
    }
    note = str(raw.get("note", "")).strip()
    if note:
        e["note"] = note
    return e


def validate(entries, cert_data=None, allow_test=False):
    """오류 문자열 목록을 돌려줍니다(비어 있으면 통과). 각 항목은 '행 N: 사유' 꼴."""
    cert_data = cert_data or load_cert_data()
    slugs = {c["slug"] for c in cert_data["certs"].values()}
    by_name = {name: c["slug"] for name, c in cert_data["certs"].items()}
    major_ids = {m["id"] for m in cert_data["majors"]}
    errors = []
    seen = {}

    for i, e in enumerate(entries, start=1):
        where = "행 %d(%s / %s)" % (i, e.get("jobId", "?"), e.get("certId", "?"))
        if not e["jobId"]:
            errors.append("행 %d: jobId 가 비었습니다" % i)
        elif e["jobId"] not in major_ids:
            errors.append("%s: 존재하지 않는 jobId 입니다" % where)
        if not e["certId"]:
            errors.append("행 %d: certId 가 비었습니다" % i)
        elif e["certId"] in by_name:
            errors.append("%s: certId 에는 슬러그를 넣습니다(예: %s)" % (where, by_name[e["certId"]]))
        elif e["certId"] not in slugs:
            errors.append("%s: 존재하지 않는 certId 입니다" % where)

        if e["sampleSize"] < 0:
            errors.append("%s: sampleSize 는 0 이상이어야 합니다" % where)
        if e["mentionRequired"] < 0 or e["mentionPreferred"] < 0:
            errors.append("%s: mentionRequired/mentionPreferred 는 0 이상이어야 합니다" % where)
        if e["mentionRequired"] + e["mentionPreferred"] > e["sampleSize"]:
            errors.append("%s: mentionRequired(%d) + mentionPreferred(%d) 가 sampleSize(%d) 보다 큽니다"
                          % (where, e["mentionRequired"], e["mentionPreferred"], e["sampleSize"]))
        if e["relevance"] not in RELEVANCE:
            errors.append("%s: relevance 는 high/mid/low 중 하나여야 합니다" % where)
        if e["targetGroup"] not in TARGET_GROUPS:
            errors.append("%s: targetGroup 은 all/large/mid/public 중 하나여야 합니다" % where)
        if not MONTH_RE.match(e["collectedAt"]):
            errors.append("%s: collectedAt 은 YYYY-MM 형식이어야 합니다(예: 2026-12)" % where)
        if e["legalRequirement"] and not e["legalNote"]:
            errors.append("%s: legalRequirement=true 이면 legalNote(법령 조항)가 필요합니다" % where)
        if not e["legalRequirement"] and e["sampleSize"] == 0:
            errors.append("%s: 표본도 없고 법령 근거도 아니면 근거 항목이 될 수 없습니다" % where)
        if not e["source"]:
            errors.append("%s: source(수집 출처)가 필요합니다" % where)
        elif not allow_test and ("예시" in e["source"] or "테스트" in e["source"]):
            errors.append("%s: source 에 '예시'/'테스트'가 있습니다. 실제 집계 출처로 바꾸거나 --allow-test 로만 검증하세요" % where)

        key = (e["jobId"], e["certId"], e["targetGroup"])
        if key in seen:
            errors.append("%s: 같은 (jobId, certId, targetGroup) 조합이 행 %d 과 중복됩니다" % (where, seen[key]))
        else:
            seen[key] = i
    return errors


def entry_key(e):
    order = {"all": 0, "large": 1, "mid": 2, "public": 3}
    return (e["jobId"], e["certId"], order.get(e["targetGroup"], 9))


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        header = [h.strip() for h in (reader.fieldnames or [])]
        missing = [f for f in FIELDS if f not in header]
        if missing:
            raise SystemExit("CSV 헤더가 다릅니다. 빠진 열: %s\n기대 헤더: %s" % (missing, ",".join(FIELDS)))
        rows = []
        for raw in reader:
            if not any((v or "").strip() for v in raw.values() if isinstance(v, str)):
                continue
            rows.append(raw)
    return rows


def build(csv_path, out_path, allow_test=False):
    cert_data = load_cert_data()
    rows = read_csv(csv_path)
    entries, raw_errors = [], []
    for i, raw in enumerate(rows, start=1):
        try:
            entries.append(normalize_entry(raw))
        except ValueError as exc:
            raw_errors.append("행 %d: %s" % (i, exc))
    errors = raw_errors + validate(entries, cert_data, allow_test=allow_test)
    if errors:
        print("검증 실패 %d건 — %s 를 쓰지 않았습니다" % (len(errors), out_path))
        for e in errors:
            print("  -", e)
        return 1
    entries.sort(key=entry_key)
    doc = {
        "schemaVersion": 1,
        "generatedAt": __import__("datetime").date.today().isoformat(),
        "asOf": max(e["collectedAt"] for e in entries) if entries else "",
        "note": "build_evidence.py 로 %s 에서 생성했습니다. 손으로 고칠 때는 같은 검증(--check)을 다시 돌리세요." % os.path.basename(csv_path),
        "entries": entries,
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
        f.write("\n")
    legal = sum(1 for e in entries if e["legalRequirement"])
    print("저장 %s — %d개 항목(법령 근거 %d · 표본 집계 %d)" % (out_path, len(entries), legal, len(entries) - legal))
    return 0


def load_json(path):
    with open(path, encoding="utf-8") as f:
        doc = json.load(f)
    if isinstance(doc, list):
        return {"entries": doc}
    return doc


def load_and_validate(path=JSON_DEFAULT, allow_test=False):
    doc = load_json(path)
    entries = [normalize_entry(e) for e in doc.get("entries", [])]
    errors = validate(entries, allow_test=allow_test)
    return doc, entries, errors


def main(argv=None):
    ap = argparse.ArgumentParser(description="자격증 순위 근거 CSV → JSON 변환/검증")
    ap.add_argument("--csv", default=CSV_DEFAULT)
    ap.add_argument("--out", default=JSON_DEFAULT)
    ap.add_argument("--check", action="store_true", help="변환하지 않고 JSON 만 검증")
    ap.add_argument("--allow-test", action="store_true", help="'예시'/'테스트' 출처도 허용(테스트 픽스처용)")
    args = ap.parse_args(argv)

    if args.check:
        doc, entries, errors = load_and_validate(args.out, allow_test=args.allow_test)
        if errors:
            print("검증 실패 %d건 — %s" % (len(errors), args.out))
            for e in errors:
                print("  -", e)
            return 1
        legal = sum(1 for e in entries if e["legalRequirement"])
        print("검증 통과 — %s · %d개 항목(법령 근거 %d · 표본 집계 %d)"
              % (args.out, len(entries), legal, len(entries) - legal))
        return 0
    return build(args.csv, args.out, allow_test=args.allow_test)


if __name__ == "__main__":
    sys.exit(main())
