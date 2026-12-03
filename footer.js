(function () {
  var BASE_TEXT = '10초컷 · 입력한 조건은 브라우저 안에서 처리돼요 (지원금 조회 땐 선택한 시·도만 서버 요청에 포함). 방문 통계(GA4)와 광고는 별도로 쓰일 수 있어요.';
  /* 링크 사이 점(·)은 줄이 바뀔 때 혼자 남아 어색해서 숨기고 간격으로 구분합니다. */
  if (!document.getElementById('footer-shared-style')) {
    var st = document.createElement('style');
    st.id = 'footer-shared-style';
    st.textContent = '.footer-sep{display:none!important}.footer-links{gap:8px 18px!important}';
    document.head.appendChild(st);
  }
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
