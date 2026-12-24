// Home page (Sage, Dec 2026): downloads and verified members count up from 0 once (2.5 s), when they
// first scroll into view (the 4.8 rating stays still); Bengali digits when the page is in Bengali. The phone Download bar shows once the top
// section has scrolled away and hides at the footer.
(function () {
  var BN = '০১২৩৪৫৬৭৮৯';
  function lang() { return document.documentElement.getAttribute('data-lang') === 'bn' ? 'bn' : 'en'; }
  function digits(s) { return lang() === 'bn' ? s.replace(/\d/g, function (d) { return BN[d]; }) : s; }

  document.addEventListener('DOMContentLoaded', function () {
    var nums = Array.prototype.slice.call(document.querySelectorAll('.nh-count'));
    nums.forEach(function (el) {
      el.dataset.done = '1';
      el.textContent = digits(parseFloat(el.dataset.to).toFixed(+el.dataset.dec || 0));
    });
    // Language switch: redraw the numbers in the new digits.
    new MutationObserver(function () {
      nums.forEach(function (el) {
        if (el.dataset.done) el.textContent = digits(parseFloat(el.dataset.to).toFixed(+el.dataset.dec || 0));
      });
    }).observe(document.documentElement, { attributes: true, attributeFilter: ['data-lang'] });

    var still = matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (!still && 'IntersectionObserver' in window) {
      var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (e) {
          if (!e.isIntersecting) return;
          io.unobserve(e.target);
          var el = e.target, to = parseFloat(el.dataset.to), dec = +el.dataset.dec || 0, t0 = performance.now();
          delete el.dataset.done;
          (function step(now) {
            var k = Math.min(1, (now - t0) / 2500), eased = 1 - Math.pow(1 - k, 2);   // 2.5 s, gentle slow-down
            el.textContent = digits((to * eased).toFixed(dec));
            if (k < 1) requestAnimationFrame(step); else el.dataset.done = '1';
          })(t0);
        });
      }, { threshold: 0.6 });
      nums.forEach(function (el) { io.observe(el); });
    }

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
