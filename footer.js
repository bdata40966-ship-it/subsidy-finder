(function () {
  var BASE_TEXT = '10초컷 · 입력 조건은 브라우저 안에서 계산·필터링돼요 (지원금 조회 땐 선택한 시·도만 서버 요청에 포함 · 방문 통계 GA4·광고 AdSense 별도)';
  var footers = document.querySelectorAll('footer[data-shared-footer]');
  for (var i = 0; i < footers.length; i++) {
    var footer = footers[i];
    var note = footer.getAttribute('data-note');
    var copy = footer.querySelector('.footer-copy, .footnote, [data-footer-copy]');
    if (copy) {
      copy.textContent = note ? BASE_TEXT + ' · ' + note : BASE_TEXT;
    }
    /* 자격증 추천 기준(/method) 링크: 푸터 링크 묶음 끝에 한 번만 붙입니다.
       모든 페이지가 /footer.js 를 불러오므로 페이지마다 HTML 을 고칠 필요가 없습니다. */
    /* /privacy·/terms 처럼 .footer-links 클래스가 없는 인라인 스타일 푸터는 첫 nav 를 쓰고,
       같은 모양이 되도록 인라인 스타일을 붙입니다. */
    var nav = footer.querySelector('.footer-links');
    var plain = false;
    if (!nav) { nav = footer.querySelector('nav'); plain = true; }
    if (nav && !nav.querySelector('a[href="/method"]')) {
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
