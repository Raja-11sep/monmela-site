// Ludo room page helper (/ludo?code=K7Q2XD&ref=AB3CDE), build 32. Without this file the page
// still offers Google Play. This adds:
//  - the room code in big letters (only a real 6-letter code from the link);
//  - Android: "Open in Mon Mela" (intent:// link: the app opens the room if installed,
//    Google Play if not);
//  - the sharer's invite code on the Google Play link (&referrer=mm_…), so the install counts
//    for them;
//  - iPhone/iPad: explain it's Android-only for now.
(function () {
  var ua = navigator.userAgent || '';
  var isIOS = /iPhone|iPad|iPod/i.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1);
  var isAndroid = /Android/i.test(ua);

  function show(id, visible) {
    var el = document.getElementById(id);
    if (el) el.hidden = !visible;
  }

  var params = new URLSearchParams(location.search);
  var code = (params.get('code') || '').toUpperCase();
  var ref = (params.get('ref') || '').toUpperCase();
  var validCode = /^[A-HJKMNP-Z2-9]{6}$/.test(code);
  var validRef = /^[A-Z0-9]{6}$/.test(ref);

  document.addEventListener('DOMContentLoaded', function () {
    show('ios', isIOS);

    var get = document.getElementById('get-btn');
    var open = document.getElementById('open-btn');
    var play = get.getAttribute('href');
    if (validRef && play.indexOf('play.google.com') !== -1) {
      play += (play.indexOf('?') === -1 ? '?' : '&') + 'referrer=mm_' + ref;
      get.href = play;
      open.setAttribute('data-fallback', play);
    }

    if (!validCode) return;
    var box = document.getElementById('code');
    box.textContent = code;
    show('code', true);

    if (!isAndroid) return;
    var host = open.getAttribute('data-host');
    var fallback = encodeURIComponent(open.getAttribute('data-fallback'));
    // intent://<host>/ludo?code=…#Intent;scheme=https;package=<app>;S.browser_fallback_url=…;end
    open.href = 'intent://' + host + '/ludo?code=' + code +
      '#Intent;scheme=https;package=com.monmela.app;S.browser_fallback_url=' + fallback + ';end';
    show('open', true);
  });
})();
