# 지원금 화면 브라우저 점검 (모의 온통청년 응답)

실제 API 키 없이 `/subsidy` 화면의 정렬·구간·혜택 아닌 공고 분리·오류 안내를 눌러 보며 확인합니다. 사이트 코드는 건드리지 않습니다.

```bash
# 저장소 루트에서
python3 tools/diagnostics/subsidy-e2e/mock_policies.py            # 오늘 날짜 기준 모의 응답(JSON) 생성
python3 tools/diagnostics/subsidy-e2e/devserver.py 8765 . &        # cleanUrls 흉내 서버(/subsidy → subsidy.html, /cert → cert.html)
python3 tools/diagnostics/subsidy-e2e/e2e_subsidy.py               # Playwright(Chromium) 점검. 실패 항목이 있으면 종료 코드 1
kill %1
```

- 모의 항목 제목은 2026-12-02 진단 출력(상위 100건)의 실제 공고 이름을 본떴습니다. 신청기간은 오늘 기준 상대 날짜입니다.
- 점검 항목: 처음 10건·마감 임박순·구간 소제목, 혜택 아닌 공고 제외와 '운영·모집 공고' 탭, '나이 확인 필요'·사유 줄, 곧 열림 배지, 대출·융자 분리, 오류 안내와 다시 불러오기, 느린 응답(지역을 고르면 미리 받기·5초 뒤 버튼 문구·45초 안에 응답이 없으면 오류 안내), 탭 이동이 해당 페이지 이동으로 이어지는지.
- 화면 캡처는 `/tmp/subsidy-e2e-shots/`에 저장됩니다.
