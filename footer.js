(function () {
  var BASE_TEXT = '10초컷 · 입력한 조건은 브라우저 안에서 처리돼요 (지원금 조회 땐 선택한 시·도만 서버 요청에 포함). 방문 통계(GA4)와 광고는 별도로 쓰일 수 있어요.';
  /* 링크 사이 점(·)은 줄이 바뀔 때 혼자 남아 어색해서 숨기고 간격으로 구분합니다. */
  if (!document.getElementById('footer-shared-style')) {
    var st = document.createElement('style');
    st.id = 'footer-shared-style';
    st.textContent = '.footer-sep{display:none!important}.footer-links{gap:8px 18px!important}';
    document.head.appendChild(st);
  }
  /* ☰ 메뉴의 '받을 수 있는 돈' · '취업 준비' 묶음(접었다 펼 수 있는 details) 공통 모양.
     메뉴 마크업이 두 종류(.nav-drawer / .drawer)라 CSS 를 페이지마다 두지 않고 여기서 한 번에 넣습니다. */
  if (!document.getElementById('nav-group-style')) {
    var gs = document.createElement('style');
    gs.id = 'nav-group-style';
    gs.textContent =
      '.nav-group>summary,.drawer-group>summary{list-style:none;display:flex;align-items:center;justify-content:space-between;gap:10px;min-height:42px;padding:0 14px;border-radius:12px;cursor:pointer;font-size:13px;font-weight:800;letter-spacing:-.01em;color:#6B7684;-webkit-tap-highlight-color:transparent;user-select:none}' +
      '.nav-group>summary::-webkit-details-marker,.drawer-group>summary::-webkit-details-marker{display:none}' +
      '.nav-group>summary::after,.drawer-group>summary::after{content:"";flex:none;width:7px;height:7px;margin-right:3px;border-right:2px solid #8B95A1;border-bottom:2px solid #8B95A1;transform:translateY(-2px) rotate(45deg);transition:transform .18s ease}' +
      '.nav-group[open]>summary::after,.drawer-group[open]>summary::after{transform:translateY(2px) rotate(-135deg)}' +
      '.nav-group>summary:hover,.drawer-group>summary:hover{background:#F2F4F6}' +
      '.nav-group>summary:focus-visible,.drawer-group>summary:focus-visible{outline:2px solid #3182F6;outline-offset:-2px}' +
      '.nav-group-body,.drawer-group-body{display:flex;flex-direction:column;gap:8px;padding:2px 0 6px}' +
      /* 맨 위 '홈' 줄: 다른 줄과 같은 모양으로 한 줄만 두고, 파란 강조는 쓰지 않습니다. */
      '.nav-item.nav-home{padding-top:12px;padding-bottom:12px}' +
      '.nav-item.nav-home[aria-current="page"]{background:none;color:var(--ink-2,#333D4B)}' +
      '.nav-item.nav-home[aria-current="page"]:hover{background:var(--bg,#F2F4F6)}' +
      /* 맨 아래 '소개 · 문의하기': 작은 두 칸으로 따로 둡니다. */
      '.nav-sub,.drawer-sub{display:grid;grid-template-columns:1fr 1fr;gap:8px}' +
      '.nav-sub{margin-top:auto;padding-top:14px}' +
      '.nav-sub+.nav-foot{margin-top:10px}' +
      '.nav-sub .nav-item{justify-content:center;text-align:center;padding:11px 8px;font-size:14px;font-weight:700;color:#6B7684;background:var(--bg,#F2F4F6)}' +
      '.nav-sub .nav-item:hover{background:#E5E8EB}' +
      '.drawer-sub{margin-top:6px;padding-top:14px;border-top:1px solid #F2F4F6}' +
      '.drawer-sub .drawer-item{justify-content:center;padding:11px 8px;font-size:14px;font-weight:700}' +
      '.drawer-sub .drawer-item span:last-child{display:none}' +
      /* 묶음을 모두 펼치면 낮은 화면에서 메뉴가 잘릴 수 있어 스크롤되게 합니다. */
      '.nav-drawer,.drawer{overflow-y:auto;overscroll-behavior:contain}';
    document.head.appendChild(gs);
  }
  /* 지금 보고 있는 페이지가 들어 있는 묶음은 열어 둡니다(나머지는 접힌 채로 시작).
     홈·지원금·자격증은 같은 메뉴를 쓰고 현재 항목을 스크립트가 바꾸므로, 메뉴를 여는 순간에도 한 번 더 맞춥니다. */
  function openCurrentGroups() {
    var groups = document.querySelectorAll('details.nav-group, details.drawer-group');
    for (var g = 0; g < groups.length; g++) {
      if (groups[g].querySelector('[aria-current="page"], .active')) groups[g].open = true;
    }
  }
  openCurrentGroups();
  document.addEventListener('click', function (e) {
    var t = e.target;
    if (t && t.closest && t.closest('#openMenuBtn, #openMenu, #menuBtn')) openCurrentGroups();
  }, true);
  var path = location.pathname.replace(/\.html$/, '').replace(/\/+$/, '');
  var onCertTab = path === '/cert' || path.indexOf('/cert/') === 0 || path === '/method';
  var footers = document.querySelectorAll('footer[data-shared-footer]');
  for (var i = 0; i < footers.length; i++) {
    var footer = footers[i];
    var note = footer.getAttribute('data-note');
    var copy = footer.querySelector('.footer-copy, .footnote, [data-footer-copy]');
    if (copy) {
      copy.textContent = note ? BASE_TEXT + ' ' + note + '.' : BASE_TEXT;
    }
    /* 자격증 추천 기준(/method) 링크: 자격증 탭(/cert, /cert/…)과 /method 에서만 푸터 링크 묶음 끝에 한 번 붙입니다.
       다른 페이지에서는 자격증과 무관해서 붙이지 않습니다(소개 페이지 4절에서 연결).
       모든 페이지가 /footer.js 를 불러오므로 페이지마다 HTML 을 고칠 필요가 없습니다. */
    /* /privacy·/terms 처럼 .footer-links 클래스가 없는 인라인 스타일 푸터는 첫 nav 를 쓰고,
       같은 모양이 되도록 인라인 스타일을 붙입니다. */
    var nav = footer.querySelector('.footer-links');
    var plain = false;
    if (!nav) { nav = footer.querySelector('nav'); plain = true; }
    if (onCertTab && nav && !nav.querySelector('a[href="/method"]')) {
      var sep = document.createElement('span');
      if (!plain) sep.className = 'footer-sep';
      sep.setAttribute('aria-hidden', 'true');
      sep.textContent = '·';
      var link = document.createElement('a');
      if (!plain) link.className = 'footer-link';
      link.href = '/method';
      link.textContent = '자격증 추천 기준';
      if (plain) link.setAttribute('style', 'color:#6B7684;text-decoration:none');
      nav.appendChild(sep);
      nav.appendChild(link);
    }
  }
})();
