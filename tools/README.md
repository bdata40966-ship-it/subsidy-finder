# 10초컷(check10.kr) 자격증 페이지 생성 스크립트

`check10.kr`의 **직무별 자격증 탭(`cert.html`·`index.html`)** 과 **정적 페이지 `/cert/*.html` 63장**, **`/method`** 페이지를 만드는 파이썬 스크립트 10개와, 그 스크립트가 실제로 읽는 입력 파일입니다.
배포용 산출물(HTML·JSON)은 이 폴더에 넣지 않았습니다. 원본은 저장소 루트(사이트 루트)와 작업 폴더에 있으며, 이 폴더는 **원래 위치 구조를 그대로 옮긴 사본**입니다.

```
tools/
├── subsidy-finder/   ← 원래 저장소 루트(사이트 루트)에 있던 스크립트 5개 + 입력 2개
├── work-cert-v2/     ← generate_cert_pages.py·apply_official_stats.py 가 import 하는 모듈(직무 원고·응시료 표)
├── work-cert-v3/     ← v3 엔진 빌드 도구 5개 + 입력 3개
└── README.md
```

## 스크립트별 입력 → 출력

| 스크립트 (원래 위치) | 역할 | 입력 | 출력(덮어쓰는 파일) |
|---|---|---|---|
| `subsidy-finder/build_cert_data.py` | **1회성** cert_data.json 마이그레이션(v1→v2: 폐지·개명 종목 정리, slug·eduRule·공식 통계 반영) | 같은 폴더 `cert_data.json`, `qnet_stats_2025.json` | 같은 폴더 **`cert_data.json`** ⚠ |
| `subsidy-finder/generate_cert_pages.py` | `/cert/{직무}.html` 30장 + `/cert/{자격증}.html` 33장 생성 | `cert_data.json`, `../work-cert-v2/major_copy_a·b·c·close.py` | **`cert/*.html` 63장** ⚠ (데이터에 없는 `cert/*.html`은 **삭제**) |
| `subsidy-finder/build_cert.py` | (v2) cert_data.json을 `cert.html`·`index.html`의 인라인 JS 블록에 주입 | `cert_data.json`, `jsdata.py`, 원문 `cert.html`·`index.html` | **`cert.html`, `index.html`** ⚠ |
| `subsidy-finder/cert_rules.py` | 모듈: 합격률 표본 처리·응시자격 문구·학습 경로 규칙 | import 시 `cert_data.json` 로드 | 없음 |
| `subsidy-finder/jsdata.py` | 모듈: HTML 안의 JS 객체 리터럴 파서/생성기 | 없음 | 없음 |
| `work-cert-v3/build_evidence.py` | 채용공고 근거 CSV → 근거 JSON 변환 + 검증 | `ranking-evidence-template.csv`, `../subsidy-finder/cert_data.json`(검증용) | `../subsidy-finder/ranking_evidence.json` ⚠ (`--check`는 읽기만) |
| `work-cert-v3/build_national_usage.py` | 고용노동부 「국가기술자격 활용도」 표 → 근거 JSON의 `nationalUsage` 절 | `national-usage.csv`, `cert_data.json` | `ranking_evidence.json` ⚠ (`--check`는 읽기만) |
| `work-cert-v3/build_cert_v3.py` | (v3) `engine_v3.js`에 근거·설정·데이터를 채워 두 HTML의 자격증 엔진 블록·문구·CSS 교체 | `ranking_evidence.json`, `engine_v3.js`, `cert_data.json` | **`cert.html`, `index.html`** ⚠ (멱등) |
| `work-cert-v3/apply_wording_audit.py` | 문구 근거 검수(2026-12-02) 반영 — 근거 없는 빈도·우대·가산점 표현을 `wording_audit.json`의 확정 문구로 교체(멱등). `평균 준비`→`예상 준비(편집 기준)` 라벨 포함 | `wording_audit.json`, `cert_data.json`, `cert.html`, `index.html`, `subsidy.html` | **`cert_data.json`, `cert.html`, `index.html`, `subsidy.html`** ⚠ |
| `work-cert-v3/build_method_page.py` | `/method`(자격증 추천 기준) 페이지 전체 생성 | `ranking_evidence.json`, `cert_data.json`, `build_cert_v3.TIER_CONFIG` | **`method.html`** ⚠ (파일 전체 새로 씀) |
| `work-cert-v3/apply_official_stats.py` | **1회성** 보강 패치(응시료 16종·합격률 13종·semi 추천 1건) | `cert_data.json`, `../work-cert-v2/overlay_meta.py`(FEE) | **`cert_data.json`** ⚠ + `work-cert-v3/backup-before/cert_data.2026-12-02.json` (멱등) |

## ⚠ 어떤 스크립트가 어떤 파일을 덮어쓰나

| 대상 | 덮어쓰는 스크립트 | 방식 |
|---|---|---|
| **`cert.html`, `index.html`** | `build_cert_v3.py` (현행), `build_cert.py` (v2) | 파일 전체가 아니라 **자격증 엔진 블록·정해진 문구·CSS만 치환**. 그 블록을 손으로 고쳤다면 사라집니다. |
| **`cert/*.html`** | `generate_cert_pages.py` | 63장을 **전부 새로 생성**하고, `cert/` 안에서 데이터에 없는 `.html`은 **삭제**. 수기 수정분은 덮어써지거나 지워집니다. |
| **`method.html`** | `build_method_page.py` | 파일 전체를 새로 씀. |
| `cert_data.json` | `build_cert_data.py`, `apply_official_stats.py` | 둘 다 1회성. |
| `ranking_evidence.json` | `build_evidence.py`, `build_national_usage.py` | `--check`면 쓰지 않음. |
| `sitemap.xml` | **없음** | 이 폴더의 스크립트는 사이트맵을 만들지 않습니다. 저장소 루트의 `generate_sitemap.py` 담당이라 포함하지 않았습니다. |

## 실행 순서

**A. 자격증 데이터(`cert_data.json`)를 고쳤을 때**

1. 백업: `cert_data.json`, `cert/`, `cert.html`, `index.html`, `method.html`
2. `cd subsidy-finder && python3 generate_cert_pages.py` → `cert/*.html` 63장
3. `cd work-cert-v3 && python3 build_cert_v3.py` → `cert.html`·`index.html` 엔진 블록
3-1. `python3 apply_wording_audit.py` → 내장 데이터(note·why·tip)와 `cert_data.json`을 검수 확정 문구로 맞춤 (`build_cert_v3.py` 다음, `generate_cert_pages.py` 앞에 실행하는 것이 안전)
4. `python3 build_method_page.py` → `method.html`
5. `cd subsidy-finder && python3 generate_sitemap.py` (사이트맵, 이 폴더 밖)
6. 배포 전 검증: `verify_cert_site.py`, `test_cert_module.py` (이 폴더 밖)

**B. 순위 근거(`ranking_evidence.json`)를 갱신했을 때**

1. `cd work-cert-v3`
2. `python3 build_evidence.py --check` (또는 `--csv ... --out ...`로 CSV→JSON)
3. `python3 build_national_usage.py --check` (또는 인자 없이 실행해 `nationalUsage` 반영)
4. `python3 build_cert_v3.py` → 5. `python3 build_method_page.py`

**1회성 — 다시 실행하지 마세요**: `build_cert_data.py`(v1→v2 마이그레이션), `apply_official_stats.py`(2026-12-02 보강). 현재 데이터에는 `build_cert_data.py`가 `KeyError: '오픽(OPIc) / 토익스피킹'`로 중단됩니다(이미 `오픽(OPIc)`·`토익스피킹(TOEIC Speaking)`으로 분리된 뒤라서). 중단은 파일을 쓰기 전에 일어납니다.
**`build_cert.py`(v2)는 현재 파일에서 실행되지 않습니다** — v3가 `getRegBadgeText`·합격률 태그·모달 등 v2 마커를 지웠기 때문(`ValueError: substring not found`). v2 시점 스냅샷에만 쓸 수 있고, 현행은 `build_cert_v3.py`입니다.

## 경로 규칙 (실행 전에 꼭 확인)

스크립트는 **자기 위치 기준 상대경로**로 파일을 찾습니다.

- `subsidy-finder/` 스크립트: `cert_data.json`, `cert/`를 **자기 폴더**에서 찾고, `../work-cert-v2`를 import 경로로 씁니다.
- `work-cert-v3/` 스크립트: `../subsidy-finder`를 **사이트 루트**로 보고 `cert.html`, `index.html`, `method.html`, `ranking_evidence.json`, `cert_data.json`을 거기서 읽고 씁니다.

따라서 이 `tools/` 안에서 그대로 돌리면 사이트가 아니라 `tools/subsidy-finder/`를 대상으로 삼습니다(지금은 비어 있어 실패). **실제 재생성은 아래처럼 원래 배치로 되돌린 뒤** 실행하세요.

```
저장소 루트/                    ← 사이트 루트
├── cert_data.json  cert.html  index.html  method.html  ranking_evidence.json  cert/   (최신본 그대로 사용)
├── generate_cert_pages.py  build_cert.py  build_cert_data.py  cert_rules.py  jsdata.py
├── qnet_stats_2025.json            ← tools/subsidy-finder/ 에서
├── work-cert-v2/                   ← tools/work-cert-v2/ 에서
└── work-cert-v3/                   ← tools/work-cert-v3/ 에서
```

참고: 합격률 표본 기준은 두 곳에 있습니다. `cert_data.json`의 `constants.MIN_SAMPLE`(100)은 **합격률 수치 표시** 기준이고, `build_cert_v3.py`의 `TIER_CONFIG.MIN_SAMPLE`(20)·`TIER1_RATIO`(0.30)·`TIER2_RATIO`(0.10)는 **순위(티어) 판정** 기준입니다.

## 입력 파일 중 저장소에 이미 있어 넣지 않은 것 / 제외한 것

| 파일 | 쓰는 스크립트 | 왜 뺐나 |
|---|---|---|
| `cert_data.json` | cert_rules, generate_cert_pages, build_cert, build_cert_data, build_cert_v3, build_evidence, build_national_usage, build_method_page, apply_official_stats | 저장소 루트의 **최신본을 그대로** 써야 함. 로컬 사본은 main보다 오래됐습니다. |
| `cert.html`, `index.html` | build_cert, build_cert_v3 | 빌드 시 읽고 덮어쓰는 배포 파일. 저장소 최신본 사용. |
| `method.html` | build_method_page(출력) | 생성물. |
| `cert/*.html` (63장) | generate_cert_pages(출력) | 생성물이라 저장소에 커밋된 것으로 충분. |
| `sitemap.xml`, `generate_sitemap.py` | — | 이 폴더 범위 밖(사이트맵 담당). |
| `work-cert-v3/backup-before/cert_data.2026-12-02.json` | apply_official_stats(백업) | `cert_data.json` 사본이라 제외. |
| `work-cert-v3/evidence-demo.json`, `missing-evidence.csv` | (테스트 픽스처·별도 리포트용) | 위 10개 스크립트가 읽지 않음. |
| `test_cert_module.py`, `verify_cert_site.py`, `test_tier_rules.py`, `compare_ranking.py`, `report_missing_evidence.py`, `render_360.py`, `js_engine.py`, `make_baseline.py` | — | 검증·테스트용. 이번 요청 범위(생성 스크립트 10개) 밖이라 제외. |

## 포함한 입력 파일 (원본 그대로, 내용 수정 없음)

| 파일 | 크기 | 정체 |
|---|---|---|
| `subsidy-finder/qnet_stats_2025.json` | 64KB | 2025년 시행 회차 큐넷 국가기술자격 통계 원자료 |
| `subsidy-finder/ranking_evidence.json` | 12KB | 순위 근거 데이터 16항목(전부 법령 요건, 공고 표본 0건). `build_evidence.py` 산출물이자 `build_cert_v3.py`·`build_method_page.py`의 입력 |
| `work-cert-v3/engine_v3.js` | 33KB | 자격증 엔진 템플릿(`__RANKING_EVIDENCE__` 등 치환 자리) |
| `work-cert-v3/national-usage.csv` | 6행 | 고용노동부 TOP20 중 이 사이트 종목 6개(건수·비중) |
| `work-cert-v3/ranking-evidence-template.csv` | 헤더+예시 3행 | 공고 집계용 CSV 템플릿(`예시 행`은 검증에서 거부됨) |
| `work-cert-v2/major_copy_a·b·c.py`, `major_copy_close.py` | 4개 | 직무별 추천 이유 원고(30개 직무) |
| `work-cert-v2/overlay_meta.py` | 1개 | 응시료·일정 등 보강 표(FEE) |

## 검증 기록 (2026-12-02)

- **복사 무결성**: 원본과 바이트 동일(md5 20/20), `py_compile` 전부 통과.
- **샌드박스 실행**(임시 폴더에서 사이트 사본으로 실행, 실제 저장소 파일은 건드리지 않음):
  - `generate_cert_pages.py` → 63장 생성, 삭제 0장. 실행 결과가 현재 `cert/*.html`과 **차이 0** → 커밋된 `cert/`가 이 스크립트 산출물임을 확인.
  - `build_cert_v3.py` → 변경 0(이미 v3 상태, 멱등), 두 파일 엔진 블록 40,088자 동일.
  - `build_method_page.py` → 현재 `method.html`과 **차이 0**.
  - `build_evidence.py --check` → 통과(16항목), `build_national_usage.py --check` → 통과(6종목).
  - `apply_official_stats.py` → 추가 0건(멱등, 응시료 33/33·합격률 30/33 보유).
  - `build_cert.py`, `build_cert_data.py` → 위 사유로 실패(쓰기 전 중단, 파일 손상 없음).
- **민감정보 스캔**: 20개 파일 × 14개 규칙(AWS·Google·GitHub·Slack 키, JWT, 개인키, 비밀번호/시크릿 할당, 이메일, 전화번호, 주민번호, 계좌번호 형태) → **0건**.
  검출되지 않은 공개 식별자만 2종 있습니다 — GA4 측정 ID `G-RMCE30HKHN`(`generate_cert_pages.py`, `build_method_page.py`가 만드는 HTML에 들어감), 네이버 사이트 소유확인 값 `4a668fde…`(`build_method_page.py`). 둘 다 라이브 HTML에 이미 공개된 값이며 자격증명이 아닙니다.

## 지원금 화면(`/subsidy`) 관련 메모 (2026-12-02)

- 지원금 목록 엔진은 **`subsidy.html`이 기준본**입니다. `index.html`(홈)과 `cert.html`(자격증)에도 같은 SPA 사본이 들어 있지만 이전 버전으로 굳어 있어, 이 두 파일은 지원금·가이드 탭을 누르면 `/subsidy`·`/guide`로 **페이지를 이동**하게 했습니다(`switchMainTab` 맨 위). 두 파일의 지원금 엔진 코드는 이제 쓰이지 않는 사본이며, 지원금 로직을 고칠 때는 `subsidy.html`만 고치면 됩니다.
- 브라우저 점검 도구: `tools/diagnostics/subsidy-e2e/` (모의 온통청년 응답으로 정렬·구간·오류 안내를 눌러 확인. 사용법은 그 폴더의 README).
