# 10초컷 (check10.kr)

생활·취업 정보를 10초 안에 확인하는 정적 사이트입니다. 지원금 조회, 계산기, 가이드, 자격증 정보를 한곳에 모았습니다.

- 운영: https://www.check10.kr
- 배포: Vercel (main 브랜치에 push하면 자동 배포)
- 광고: Google AdSense

## 구조

```
index.html            홈
*.html                각 도구·가이드 페이지 (루트 23장)
cert/                 자격증 상세 63장
api/policies.js       온통청년 청년정책 API 중계 (Vercel Serverless Function)
tools/                콘텐츠 생성·검사 스크립트 (배포에서 제외, .vercelignore)
sitemap.xml, robots.txt, ads.txt
```

## 로컬에서 보기

빌드 과정이 없습니다. 정적 HTML을 그대로 열거나, 로컬 서버로 확인하세요.

```bash
python3 -m http.server 8000
# http://localhost:8000
```

`/api/policies`는 서버리스 함수라 로컬에서는 아래 모의 서버로 대체합니다.

```bash
python3 tools/diagnostics/subsidy-e2e/devserver.py
```

## 환경변수

| 이름 | 용도 |
| --- | --- |
| `YOUTHCENTER_API_KEY` | 온통청년(한국고용정보원) 청년정책API 인증키. 서버에서만 사용하며 클라이언트로 내보내지 않습니다. |

## API 남용 방지

`/api/policies`는 누구나 호출할 수 있는 공개 주소라, 온통청년 API 일일 한도를 남이 소진하지 못하도록 두 겹으로 막습니다.

- 출처 검사: `Origin`/`Referer` 호스트가 `check10.kr`, `www.check10.kr`, `*.vercel.app`이 아니면 403
- IP당 분당 60회 제한: 초과하면 429와 `Retry-After: 60`
- 응답은 엣지 캐시(최대 6시간)와 인스턴스 메모리 캐시(10분)를 함께 사용합니다

> 인스턴스 메모리 기반 제한이라 서버가 여러 대로 늘어나면 완벽하지는 않습니다. 그래도 "무제한"을 "비싼 공격"으로 바꾸는 것이 목적입니다.

## 콘텐츠 생성기 주의

`cert/*.html` 63장, `cert.html`, `index.html`의 자격증 블록, `method.html`은 `tools/`의 파이썬 스크립트가 덮어씁니다. HTML을 직접 고치면 다음 생성 때 사라질 수 있으니, 먼저 생성기와 산출물이 어긋나는지 확인하세요.

## 문의

- 이메일: bdata40966@gmail.com
- 사이트 내 문의 페이지: https://www.check10.kr/contact
