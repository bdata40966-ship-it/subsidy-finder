#!/usr/bin/env python3
"""AdSense 게시자 ID를 받은 뒤 한 번에 적용하는 스크립트 (여러 번 실행해도 결과 동일).

사용법 (저장소 루트에서):
    python3 tools/adsense/apply_adsense.py --pub ca-pub-1234567890123456          # 적용
    python3 tools/adsense/apply_adsense.py --pub ca-pub-1234567890123456 --dry    # 바뀔 파일만 확인
    python3 tools/adsense/apply_adsense.py --remove                                # 코드·ads.txt 제거

하는 일
  1) 루트 *.html 과 cert/*.html 의 <head> 안에 AdSense 스크립트 한 줄을 넣거나(이미 있으면 교체) 제거합니다.
  2) ads.txt 를 만듭니다:  google.com, pub-<숫자>, DIRECT, f08c47fec0942fa0
  3) 게시자 ID 형식(ca-pub- + 숫자 16자리)이 아니면 아무것도 바꾸지 않고 종료합니다.

  4) 광고를 넣지 않는 페이지(EXCLUDE)에는 코드를 넣지 않고, 이미 있으면 지웁니다.
     404·공지사항(색인 제외)·문의·이용약관·개인정보처리방침은 게시자 콘텐츠가 거의 없는 페이지라
     광고를 두지 않습니다(구글 게시자 정책: 콘텐츠 없는 페이지에 광고 금지).

주의
  - cert/*.html 은 generate_cert_pages.py 로 다시 만들면 스크립트 줄이 사라집니다.
    자격증 페이지를 재생성한 뒤에는 이 스크립트를 한 번 더 실행하세요.
  - 게시자 ID는 AdSense 계정 화면에서 확인한 값을 그대로 사용하세요. 임의 값을 넣지 마세요.
"""
import argparse
import glob
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
# 광고 코드를 넣지 않는 루트 페이지(내용이 거의 없거나 색인에서 뺀 페이지)
EXCLUDE = {'404.html', 'notice.html', 'contact.html', 'terms.html', 'privacy.html'}
PUB_RE = re.compile(r'^ca-pub-(\d{16})$')
# 이전에 넣은 줄(어떤 ID든) 을 찾아 지우는 패턴
TAG_RE = re.compile(
    r'[ \t]*<script async src="https://pagead2\.googlesyndication\.com/pagead/js/adsbygoogle\.js\?client=ca-pub-\d+" crossorigin="anonymous"></script>[ \t]*\n?')


def snippet(pub):
    return ('<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=%s" '
            'crossorigin="anonymous"></script>\n' % pub)


def pages():
    return sorted(glob.glob(os.path.join(ROOT, '*.html')) + glob.glob(os.path.join(ROOT, 'cert', '*.html')))


def transform(text, pub):
    """pub=None 이면 제거, 아니면 </head> 바로 앞에 한 줄 삽입."""
    cleaned = TAG_RE.sub('', text)
    if pub is None:
        return cleaned
    idx = cleaned.find('</head>')
    if idx == -1:
        return None
    return cleaned[:idx] + snippet(pub) + cleaned[idx:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pub', help='예: ca-pub-1234567890123456')
    ap.add_argument('--remove', action='store_true')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()

    if a.remove == bool(a.pub):
        ap.error('--pub 또는 --remove 중 하나만 지정하세요.')
    pub = None
    if a.pub:
        if not PUB_RE.match(a.pub):
            print('게시자 ID 형식이 아닙니다 (ca-pub- 뒤에 숫자 16자리). 변경 없음.', file=sys.stderr)
            return 2
        pub = a.pub

    changed, skipped = [], []
    for path in pages():
        with open(path, encoding='utf-8') as f:
            old = f.read()
        skip_ads = os.path.dirname(path) == ROOT and os.path.basename(path) in EXCLUDE
        new = transform(old, None if skip_ads else pub)
        if new is None:
            skipped.append(os.path.relpath(path, ROOT))
            continue
        if new != old:
            changed.append(os.path.relpath(path, ROOT))
            if not a.dry:
                with open(path, 'w', encoding='utf-8', newline='') as f:
                    f.write(new)

    ads = os.path.join(ROOT, 'ads.txt')
    if pub:
        line = 'google.com, pub-%s, DIRECT, f08c47fec0942fa0\n' % PUB_RE.match(pub).group(1)
        cur = open(ads, encoding='utf-8').read() if os.path.exists(ads) else None
        if cur != line:
            changed.append('ads.txt')
            if not a.dry:
                with open(ads, 'w', encoding='utf-8', newline='') as f:
                    f.write(line)
    elif os.path.exists(ads):
        changed.append('ads.txt (삭제)')
        if not a.dry:
            os.remove(ads)

    print(('[미리보기] ' if a.dry else '') + '바뀐 파일 %d개' % len(changed))
    for c in changed[:10]:
        print('  ', c)
    if len(changed) > 10:
        print('   …')
    if skipped:
        print('</head> 없음으로 건너뜀:', skipped)
    return 0


if __name__ == '__main__':
    sys.exit(main())
