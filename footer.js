(function () {
  var BASE_TEXT = '10초컷 · 입력하신 조건은 서버로 전송·저장되지 않아요 (방문 통계 GA4·광고 AdSense 별도)';
  var footers = document.querySelectorAll('footer[data-shared-footer]');
  for (var i = 0; i < footers.length; i++) {
    var footer = footers[i];
    var note = footer.getAttribute('data-note');
    var copy = footer.querySelector('.footer-copy, .footnote, [data-footer-copy]');
    if (copy) {
      copy.textContent = note ? BASE_TEXT + ' · ' + note : BASE_TEXT;
    }
  }
})();
