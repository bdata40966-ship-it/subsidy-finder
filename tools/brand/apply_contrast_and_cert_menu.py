"""디자인 A·B 적용 (2026-12-04, 사용자 검토 후 승인).

A. 회색 글씨 대비 개선(WCAG AA 4.5:1 이상)
   --sub #6B7684 → #5B6675, --sub-2·--muted #8B95A1 → #636E7B,
   글자색으로 직접 쓴 #6B7684·#8B95A1 도 같은 값으로, 홈 '전체 보기' 링크는 --blue-strong.
B. 자격증 상세(cert/*.html) 헤더를 다른 페이지와 같은 메뉴 버튼 + 오른쪽 서랍 메뉴로 통일.
   서랍 스타일·마크업·스크립트는 가이드 페이지(guide-severance.html)와 같고,
   '취업 준비' 묶음을 펼치고 '직무별 자격증'을 현재 위치로 표시합니다.

루트 *.html, cert/*.html, footer.js 를 고칩니다. 여러 번 돌려도 결과가 같습니다.
생성기(generate_cert_pages.py, build_method_page.py)도 같은 값으로 이미 맞춰 두었습니다.
사용: python tools/brand/apply_contrast_and_cert_menu.py   (저장소 루트에서)
"""
import glob
import os
import re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CR = chr(13)

SUB, MUTED = "#5B6675", "#636E7B"
COLOR_SUBS = [
    ("--sub:#6B7684", "--sub:" + SUB),
    ("--sub-2:#8B95A1", "--sub-2:" + MUTED),
    ("--muted:#8B95A1", "--muted:" + MUTED),
    ("color:#6B7684", "color:" + SUB),
    ("color:#8B95A1", "color:" + MUTED),
    (".home-more{font-size:13px;font-weight:700;color:var(--blue);",
     ".home-more{font-size:13px;font-weight:700;color:var(--blue-strong);"),
]

OLD_TOPNAV_CSS = ("  .topnav{display:flex;gap:12px;font-size:13px;font-weight:700;color:var(--sub)}\n"
                  "  .topnav a:hover{color:var(--blue)}\n")
OLD_TOPNAV_HTML = """    <nav class="topnav" aria-label="주요 메뉴">
      <a href="/subsidy">지원금</a>
      <a href="/cert">직무별 자격증</a>
      <a href="/guide">가이드</a>
    </nav>
"""
MENU_BTN = """    <button class="menu-btn" type="button" id="openMenu" aria-label="전체 메뉴 열기">
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M4 6h16M4 12h16M4 18h16"/></svg>
    </button>
"""
DRAWER = """<div class="drawer-backdrop" id="drawerBackdrop" hidden></div>
<aside class="drawer" id="drawer" aria-label="전체 메뉴" hidden>
  <div class="drawer-head"><span class="drawer-title">10초컷 메뉴</span><button class="drawer-close" type="button" id="closeMenu" aria-label="메뉴 닫기">✕</button></div>
  <nav class="drawer-list">
    <a class="drawer-item" href="/"><span>홈</span><span>›</span></a>
    <details class="drawer-group" data-group="money">
      <summary>받을 수 있는 돈</summary>
      <div class="drawer-group-body">
        <a class="drawer-item" href="/subsidy"><span>청년 지원금 찾기</span><span>›</span></a>
        <a class="drawer-item" href="/unemployment"><span>실업급여 계산기</span><span>›</span></a>
        <a class="drawer-item" href="/severance"><span>퇴직금 계산기</span><span>›</span></a>
        <a class="drawer-item" href="/rent-tax"><span>월세 세액공제 계산기</span><span>›</span></a>
      </div>
    </details>
    <details class="drawer-group" open data-group="job">
      <summary>취업 준비</summary>
      <div class="drawer-group-body">
        <a class="drawer-item active" href="/cert"><span>직무별 자격증</span><span>›</span></a>
      </div>
    </details>
    <details class="drawer-group" data-group="board">
      <summary>게시판</summary>
      <div class="drawer-group-body">
        <a class="drawer-item" href="/guide"><span>핵심 가이드</span><span>›</span></a>
        <a class="drawer-item" href="/notice"><span>공지사항</span><span>›</span></a>
      </div>
    </details>
    <div class="drawer-sub">
      <a class="drawer-item" href="/about"><span>소개</span><span>›</span></a>
      <a class="drawer-item" href="/contact"><span>문의하기</span><span>›</span></a>
    </div>
  </nav>
</aside>
<script>
(function(){var o=document.getElementById('openMenu'),c=document.getElementById('closeMenu'),d=document.getElementById('drawer'),b=document.getElementById('drawerBackdrop');
function s(v){if(v){b.hidden=false;d.hidden=false;requestAnimationFrame(function(){b.classList.add('show');d.classList.add('show');});}else{b.classList.remove('show');d.classList.remove('show');setTimeout(function(){b.hidden=true;d.hidden=true;},220);}}
o.onclick=function(){s(true)};c.onclick=function(){s(false)};b.onclick=function(){s(false)};document.addEventListener('keydown',function(e){if(e.key==='Escape'&&!d.hidden)s(false)});})();
</script>
"""


def drawer_css():
    """가이드 페이지의 메뉴 버튼·서랍 CSS를 가져와 cert 페이지 변수 이름으로 바꿉니다."""
    s = open(os.path.join(ROOT, "guide-severance.html"), encoding="utf-8").read().replace(CR + "\n", "\n")
    lines = [l for l in s.split("\n") if re.match(r"  \.(menu-btn|drawer)", l)]
    css = "\n".join(lines) + "\n"
    for a, b in (("--line-2", "--line2"), ("--blue-bg", "--bluebg"), ("--blue-deep", "--deep")):
        css = css.replace("var(" + a + ")", "var(" + b + ")")
    return css


def patch(path, cert=False, css=None):
    raw = open(path, encoding="utf-8", newline="").read()
    crlf = (CR + "\n") in raw
    s = raw.replace(CR + "\n", "\n")
    for a, b in COLOR_SUBS:
        s = s.replace(a, b)
    if cert and OLD_TOPNAV_HTML in s:
        assert s.count(OLD_TOPNAV_CSS) == 1, path
        s = s.replace(OLD_TOPNAV_CSS, css)
        s = s.replace(OLD_TOPNAV_HTML, MENU_BTN)
        anchor = '  <script src="/footer.js" defer></script>\n</body>'
        assert s.count(anchor) == 1, path
        s = s.replace(anchor, DRAWER + anchor)
    if crlf:
        s = s.replace("\n", CR + "\n")
    if s != raw:
        open(path, "w", encoding="utf-8", newline="").write(s)
        return True
    return False


def main():
    css = drawer_css()
    changed = 0
    for p in glob.glob(os.path.join(ROOT, "*.html")) + [os.path.join(ROOT, "footer.js")]:
        changed += patch(p)
    for p in glob.glob(os.path.join(ROOT, "cert", "*.html")):
        changed += patch(p, cert=True, css=css)
    print("changed files:", changed)


if __name__ == "__main__":
    main()
