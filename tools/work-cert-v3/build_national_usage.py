"""고용노동부·한국산업인력공단 「채용시장에서의 국가기술자격 활용도」 표를
ranking_evidence.json 의 nationalUsage 절로 옮깁니다.

원문
  보도자료(2024-11-27) 「채용시장에서의 국가기술자격 활용도」 분석 결과 발표
  https://www.moel.go.kr/news/enews/report/enewsView.do?news_seq=17284
  - 2023년 고용24 전체 채용공고 1,674,560건 중 127,612건(7.62%)이 국가기술자격을
    채용요건으로 정하거나 우대
  - 참고1 '23년도 국가기술자격 종목별 채용공고 건수 TOP20 (건수·비중)
  비중은 127,612건(자격을 요건·우대로 적은 공고)을 분모로 한 값입니다.

이 절은 직무별 표본(sampleSize)과 모수가 달라 티어 계산에는 쓰지 않고,
카드의 '전국 채용공고 언급' 줄과 /method 표에 참고로만 표시합니다.

실행: cd work-cert-v3 && python3 build_national_usage.py
검증만: python3 build_national_usage.py --check
"""
import argparse
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(os.path.dirname(HERE), "subsidy-finder")
CSV_PATH = os.path.join(HERE, "national-usage.csv")
EVIDENCE = os.path.join(SITE, "ranking_evidence.json")

META = {
    "title": "「채용시장에서의 국가기술자격 활용도」 분석 결과",
    "publisher": "고용노동부·한국산업인력공단",
    "publishedAt": "2024-11-27",
    "url": "https://www.moel.go.kr/news/enews/report/enewsView.do?news_seq=17284",
    "period": "2023",
    "populationPostings": 1674560,
    "certifiedPostings": 127612,
    "shareOfAllPostings": 0.0762,
    "basis": "고용24 2023년 전체 채용공고 가운데 국가기술자격을 채용요건·우대로 적은 공고",
    "note": ("비중은 전체 공고(1,674,560건)가 아니라 자격을 요건·우대로 적은 공고(127,612건)를 "
             "분모로 한 값입니다. 직무별로 수집한 표본과 모수가 달라 추천 단계에는 쓰지 않고, "
             "카드의 전국 참고 줄과 /method 표에만 표시합니다."),
}

FIELDS = ("certId", "rank", "count", "share")


def load_cert_slugs():
    with open(os.path.join(SITE, "cert_data.json"), encoding="utf-8") as f:
        data = json.load(f)
    return {c["slug"] for c in data["certs"].values()}


def read_rows():
    with open(CSV_PATH, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        header = [h.strip() for h in (reader.fieldnames or [])]
        missing = [h for h in FIELDS if h not in header]
        if missing:
            raise SystemExit("CSV 헤더가 다릅니다. 빠진 열: %s" % missing)
        rows = []
        for raw in reader:
            if not any((v or "").strip() for v in raw.values() if isinstance(v, str)):
                continue
            rows.append({
                "certId": raw["certId"].strip(),
                "rank": int(raw["rank"]),
                "count": int(raw["count"]),
                "share": float(raw["share"]),
            })
    return rows


def validate(rows):
    slugs = load_cert_slugs()
    errors = []
    seen_id, seen_rank = set(), set()
    for i, r in enumerate(rows, start=1):
        if r["certId"] not in slugs:
            errors.append("행 %d: 없는 certId %s" % (i, r["certId"]))
        if r["certId"] in seen_id:
            errors.append("행 %d: certId 중복 %s" % (i, r["certId"]))
        if r["rank"] in seen_rank:
            errors.append("행 %d: rank 중복 %d" % (i, r["rank"]))
        if not (1 <= r["rank"] <= 20):
            errors.append("행 %d: rank 는 TOP20 안(1~20)이어야 합니다" % i)
        if r["count"] <= 0 or r["count"] > META["certifiedPostings"]:
            errors.append("행 %d: count 범위 오류" % i)
        calc = r["count"] / META["certifiedPostings"]
        if abs(calc - r["share"]) > 0.0006:
            errors.append("행 %d: share %.3f 가 count/모수 %.4f 와 다릅니다(0.1%%p 반올림 허용)"
                          % (i, r["share"], calc))
        seen_id.add(r["certId"])
        seen_rank.add(r["rank"])
    return errors


def patch(rows):
    with open(EVIDENCE, encoding="utf-8") as f:
        doc = json.load(f)
    doc["nationalUsage"] = dict(META, certs=sorted(rows, key=lambda r: r["rank"]))
    with open(EVIDENCE, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
        f.write("\n")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    rows = read_rows()
    errors = validate(rows)
    if errors:
        print("검증 실패 %d건" % len(errors))
        for e in errors:
            print("  -", e)
        return 1
    if args.check:
        print("검증 통과 — %d종목 (모수 %d건)" % (len(rows), META["certifiedPostings"]))
        return 0
    patch(rows)
    print("저장 %s — nationalUsage %d종목" % (EVIDENCE, len(rows)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
