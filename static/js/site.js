(function () {
  var y = document.querySelector('[data-year]');
  if (y) y.textContent = new Date().getFullYear();

  // Close the mobile menu after picking a link.
  document.querySelectorAll('.mnav a').forEach(function (a) {
    a.addEventListener('click', function () { a.closest('details').removeAttribute('open'); });
  });

  var form = document.getElementById('quote');
  if (!form) return;

  // Preselect the service when arriving from a service page (?service=slug).
  var slug = new URLSearchParams(location.search).get('service');
  if (slug) {
    var opt = form.querySelector('option[data-slug="' + slug.replace(/[^a-z0-9-]/gi, '') + '"]');
    if (opt) opt.selected = true;
  }

  var msg = form.querySelector('.form__msg');
  function say(text, cls) { msg.textContent = text; msg.className = 'form__msg ' + (cls || ''); }

  form.addEventListener('submit', function (ev) {
    ev.preventDefault();
    if (form.botcheck && form.botcheck.checked) return;
    if (!form.dataset.key) {
      say('This demo form is not connected yet. Email ' + form.dataset.mail + ' instead.', 'bad');
      return;
    }
    var btn = form.querySelector('button[type=submit]');
    btn.disabled = true;
    say('Sending...');
    var data = Object.fromEntries(new FormData(form).entries());
    fetch('https://api.web3forms.com/submit', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify(data)
    }).then(function (r) { return r.json(); }).then(function (r) {
      if (r.success) { form.reset(); say(form.dataset.ok, 'ok'); }
      else { say('That didn\'t send. Please call or email us instead.', 'bad'); }
    }).catch(function () {
      say('That didn\'t send. Please call or email us instead.', 'bad');
    }).finally(function () { btn.disabled = false; });
  });
})();
