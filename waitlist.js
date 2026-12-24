// Download page: the iPhone waitlist form. Sends the email to Supabase (public.join_ios_waitlist,
// which can only add to the list), then shows one of: done, check the email, try again.
(function () {
  document.addEventListener('DOMContentLoaded', function () {
    var form = document.getElementById('ios-wait');
    if (!form) return;
    var input = form.querySelector('input[type=email]');
    var button = form.querySelector('button[type=submit]');

    function say(kind) {
      ['ok', 'bad', 'fail'].forEach(function (k) {
        form.querySelector('.ios-' + k).hidden = k !== kind;
      });
    }

    form.addEventListener('submit', function (e) {
      e.preventDefault();
      if (form.website.value) { say('ok'); return; }   // the hidden field: only bots fill it
      var email = input.value.trim();
      if (!/^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/.test(email)) { say('bad'); input.focus(); return; }
      button.disabled = true;
      fetch(form.dataset.url + '/rest/v1/rpc/join_ios_waitlist', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', apikey: form.dataset.key },
        body: JSON.stringify({ p_email: email, p_source: 'download' })
      }).then(function (r) { return r.ok ? r.json() : 'fail'; })
        .then(function (res) {
          if (res === 'ok') { say('ok'); form.querySelector('.ios-row').hidden = true; }
          else say(res === 'bad_email' ? 'bad' : 'fail');
        })
        .catch(function () { say('fail'); })
        .then(function () { button.disabled = false; });
    });
  });
})();
