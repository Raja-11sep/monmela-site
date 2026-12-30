// Home page (Sage, Dec 2026): the hero numbers (verified members, the rating, and downloads once
// shown) count up from 0 to the final number (2.5 s), stay there 3 s, then start again, for as long
// as they are on screen (Raja 30 Dec). Off-screen, in a hidden tab or with reduced motion they simply show the final number.
// Bengali digits when the page is in Bengali. The phone Download bar shows once the top
// section has scrolled away and hides at the footer.
(function () {
  var BN = '০১২৩৪৫৬৭৮৯';
  function lang() { return document.documentElement.getAttribute('data-lang') === 'bn' ? 'bn' : 'en'; }
  function digits(s) { return lang() === 'bn' ? s.replace(/\d/g, function (d) { return BN[d]; }) : s; }

  document.addEventListener('DOMContentLoaded', function () {
    var nums = Array.prototype.slice.call(document.querySelectorAll('.nh-count'));
    var UP = 2500, HOLD = 3000;   // count up, then stay on the final number
    var raf = 0, t0 = 0, inView = false;

    // k = 0..1 through the count-up; 1 = the final number.
    function show(k) {
      nums.forEach(function (el) {
        var to = parseFloat(el.dataset.to), dec = +el.dataset.dec || 0;
        var v = k >= 1 ? to : to * (1 - Math.pow(1 - k, 2));   // from 0, gentle slow-down near the end
        el.textContent = digits(dec ? v.toFixed(dec) : String(k >= 1 ? to : Math.floor(v)));
      });
    }
    function tick(now) {
      show(Math.min(1, ((now - t0) % (UP + HOLD)) / UP));
      raf = requestAnimationFrame(tick);
    }
    function start() { if (!raf) { t0 = performance.now(); raf = requestAnimationFrame(tick); } }
    function stop() { if (raf) { cancelAnimationFrame(raf); raf = 0; } show(1); }

    show(1);
    // Language switch: redraw in the new digits (the loop does it by itself while running).
    new MutationObserver(function () { if (!raf) show(1); })
      .observe(document.documentElement, { attributes: true, attributeFilter: ['data-lang'] });

    var still = matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (nums.length && !still && 'IntersectionObserver' in window) {
      new IntersectionObserver(function (entries) {
        inView = entries[entries.length - 1].isIntersecting;
        if (inView && !document.hidden) start(); else stop();
      }, { threshold: 0.6 }).observe(nums[0].closest('.nh-stats') || nums[0]);
      document.addEventListener('visibilitychange', function () {
        if (document.hidden) stop(); else if (inView) start();
      });
    }

    // Two numbers only (downloads hidden): centre the row under the hero's Download button.
    var row = document.querySelector('.nh-hero .nh-stats-2'), btn = document.querySelector('.nh-hero .nh-cta .nh-dl');
    function centre() {
      if (!row || !btn) return;
      // Hold each number at its final width so the row doesn't shift while it counts.
      nums.forEach(function (el) {
        var now = el.textContent, to = parseFloat(el.dataset.to), dec = +el.dataset.dec || 0;
        el.style.minWidth = '';
        el.textContent = digits(dec ? to.toFixed(dec) : String(to));
        el.style.minWidth = el.getBoundingClientRect().width + 'px';
        el.textContent = now;
      });
      row.style.setProperty('--under-dl', '0px');
      var b = btn.getBoundingClientRect(), r = row.getBoundingClientRect();
      row.style.setProperty('--under-dl', Math.round((b.left + b.width / 2) - (r.left + r.width / 2)) + 'px');
    }
    centre();
    window.addEventListener('resize', centre);
    window.addEventListener('load', centre);   // after the web fonts, which change both widths
    new MutationObserver(centre).observe(document.documentElement, { attributes: true, attributeFilter: ['data-lang'] });

    var bar = document.querySelector('.sticky-dl'), hero = document.querySelector('.nh-hero'),
        foot = document.querySelector('.site-foot');
    if (!bar || !hero || !foot || !('IntersectionObserver' in window)) return;
    var seen = new Map();
    var watch = new IntersectionObserver(function (es) {
      es.forEach(function (e) { seen.set(e.target, e.isIntersecting); });
      bar.classList.toggle('on', !seen.get(hero) && !seen.get(foot));
    });
    watch.observe(hero);
    watch.observe(foot);
  });
})();
