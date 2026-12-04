#!/usr/bin/env python3
"""10초컷 로고(logo.svg)를 사이트 전체에 한 번에 적용합니다. 여러 번 실행해도 결과는 같습니다.

사용법 (저장소 루트에서):
    python3 tools/brand/apply_brand.py                 # 저장소에 적용
    python3 tools/brand/apply_brand.py --root /tmp/x   # 다른 폴더(미리보기용 복사본)에 적용

하는 일
  1) favicon.svg · favicon.ico(16/32/48) · apple-touch-icon.png(180) 를 logo.svg 로 다시 만듭니다.
  2) 모든 페이지 헤더의 로고(.brand-mark)를 같은 SVG 로 바꾸고, 로고 크기·글씨·간격 CSS 를 한 규격으로 맞춥니다.
  3) 홈·내 지원금·자격증 페이지가 탭에 따라 로고 그림을 바꾸던 스크립트를 없앱니다(로고는 어디서나 같게).
  4) og-*.png 왼쪽 위의 예전 번개 로고만 새 로고로 바꿉니다(문구·배경은 그대로).
Playwright(Chromium)와 Pillow 가 필요합니다.
"""
import argparse, glob, io, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC_ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))

# 헤더에서 쓰는 한 규격 (로고 28px + 글씨 17px)
MARK_CSS = '.brand-mark{width:28px;height:28px;flex:none;display:block}.brand-mark svg{width:100%;height:100%;display:block}'


def logo_inline(size_attrs=''):
    svg = open(os.path.join(HERE, 'logo.svg'), encoding='utf-8').read()
    # 헤더 안에서는 id 충돌을 피하려고 mask id 를 페이지 안에서 한 번만 쓰도록 한다(헤더는 페이지당 1개).
    svg = re.sub(r'<\?xml[^>]*\?>\s*', '', svg)
    svg = svg.replace('width="64" height="64"', '', 1)
    svg = svg.replace('<svg ', '<svg aria-hidden="true" focusable="false" ', 1)
    return re.sub(r'\s*\n\s*', '', svg)


def render_png(size, full_bleed=False):
    from playwright.sync_api import sync_playwright
    svg = open(os.path.join(HERE, 'logo.svg'), encoding='utf-8').read()
    if full_bleed:
        svg = svg.replace('rx="15"', 'rx="0"', 1)
    html = '<html><body style="margin:0;background:transparent">%s</body></html>' % svg.replace('width="64" height="64"', 'width="%d" height="%d"' % (size, size), 1)
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={'width': size, 'height': size}, device_scale_factor=1)
        pg.set_content(html)
        png = pg.screenshot(omit_background=True, clip={'x': 0, 'y': 0, 'width': size, 'height': size})
        b.close()
    return png


def write_icons(root):
    from PIL import Image
    open(os.path.join(root, 'favicon.svg'), 'w', encoding='utf-8', newline='').write(open(os.path.join(HERE, 'logo.svg'), encoding='utf-8').read())
    big = Image.open(io.BytesIO(render_png(512))).convert('RGBA')
    sizes = [(16, 16), (32, 32), (48, 48)]
    big.save(os.path.join(root, 'favicon.ico'), format='ICO', sizes=sizes)
    at = Image.open(io.BytesIO(render_png(180, full_bleed=True))).convert('RGB')
    at.save(os.path.join(root, 'apple-touch-icon.png'), optimize=True)
    big.resize((512, 512), Image.LANCZOS).save(os.path.join(root, 'logo-512.png'), optimize=True)


def patch_html(root):
    mark = logo_inline()
    changed = 0
    paths = sorted(glob.glob(os.path.join(root, '*.html'))) + sorted(glob.glob(os.path.join(root, 'cert', '*.html')))
    for path in paths:
        s = open(path, encoding='utf-8').read()
        o = s
        # 1) 로고 안쪽 그림 교체: <span class="brand-mark" ...> ... </span>
        s, n = re.subn(r'(<span class="brand-mark"[^>]*>)\s*(?:<svg.*?</svg>)?\s*(</span>)', lambda m: m.group(1) + mark + m.group(2), s, count=1, flags=re.S)
        if n:
            # 2) .brand-mark CSS 한 규격으로 (여러 줄이든 한 줄이든)
            s = re.sub(r'  \.brand-mark\{[^}]*\}\n', '  ' + MARK_CSS + '\n', s, count=1)
            # 3) 글씨·간격 통일: 17px / 800 / gap 9px
            s = re.sub(r'(  \.brand\{display:flex;align-items:center;)gap:\d+px;font-weight:\d+;font-size:\d+px;', r'\1gap:9px;font-weight:800;font-size:17px;', s, count=1)
            # 4) 흰 상단바 계열(.topbar-in padding 12px → 높이 52px)로 높이 통일
            s = re.sub(r'(\.topbar-in\{\s*max-width:\d+px;margin:0 auto;)padding:12px 16px;', r'\1height:52px;padding:0 16px;', s, count=1)
        # 5) 탭마다 로고 그림을 바꾸던 스크립트 제거
        s = re.sub(r"\n  const bm = \$\('#brandMark'\);\n  if \(bm\) \{.*?\n  \}\n(?=  const fn = \$\('#footnote'\);)", '\n', s, count=1, flags=re.S)
        if s != o:
            open(path, 'w', encoding='utf-8', newline='').write(s)
            changed += 1
    return changed


def patch_og(root):
    from PIL import Image
    import numpy as np
    tile = Image.open(io.BytesIO(render_png(512))).convert('RGBA')
    n = 0
    for path in sorted(glob.glob(os.path.join(root, 'og-*.png'))):
        if os.path.basename(path) == 'og-thumb-v3.png':
            continue
        im = Image.open(path).convert('RGB')
        a = np.asarray(im).astype(int)
        reg = a[:200, :260]
        blue = (abs(reg[..., 0] - 49) < 40) & (abs(reg[..., 1] - 130) < 40) & (abs(reg[..., 2] - 246) < 25)
        ys, xs = np.where(blue)
        if len(xs) < 200:
            continue
        x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
        w, h = x1 - x0 + 1, y1 - y0 + 1
        size = max(w, h)
        # 예전 타일 자리의 배경색으로 한 번 지운 뒤 새 로고를 같은 자리에 올린다
        pad = 3
        bg = tuple(a[max(y0 - pad - 2, 0), max(x0 - pad - 2, 0)])
        px = im.load()
        for yy in range(y0 - pad, y1 + pad + 1):
            for xx in range(x0 - pad, x1 + pad + 1):
                px[xx, yy] = bg
        t = tile.resize((size, size), Image.LANCZOS)
        im.paste(t, (x0 - (size - w) // 2, y0 - (size - h) // 2), t)
        im.save(path, optimize=True)
        n += 1
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default=SRC_ROOT)
    ap.add_argument('--skip-og', action='store_true')
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    write_icons(root)
    print('아이콘 파일 생성 완료')
    print('HTML 수정 %d개' % patch_html(root))
    if not a.skip_og:
        print('OG 이미지 로고 교체 %d개' % patch_og(root))


if __name__ == '__main__':
    sys.exit(main())
