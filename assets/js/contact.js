// Contact form with no backend.
// - If the form has a data-email address: opens the visitor's email app (mailto:)
//   with the subject and message already filled in.
// - Otherwise: copies the message to the clipboard and opens the LinkedIn profile.
(function () {
  var form = document.getElementById('contact-form');
  if (!form) return;

  var email = (form.dataset.email || '').trim();
  var linkedin = (form.dataset.linkedin || '').trim();
  var profileUrl = 'https://www.linkedin.com/in/' + encodeURIComponent(linkedin) + '/';

  var nameEl = form.querySelector('#cf-name');
  var topicEl = form.querySelector('#cf-topic');
  var msgEl = form.querySelector('#cf-message');
  var errorEl = form.querySelector('#cf-error');
  var doneEl = form.querySelector('#cf-done');
  var doneText = form.querySelector('#cf-done-text');
  var outputEl = form.querySelector('#cf-output');
  var copyBtn = form.querySelector('#cf-copy');

  function showError(text, field) {
    errorEl.textContent = text;
    errorEl.hidden = false;
    if (field) { field.setAttribute('aria-invalid', 'true'); field.focus(); }
  }

  function clearErrors() {
    errorEl.hidden = true;
    [nameEl, msgEl].forEach(function (f) { f.removeAttribute('aria-invalid'); });
  }

  function compose() {
    var name = nameEl.value.trim();
    var topic = topicEl.value;
    var body = 'Hi Richard,\n\n' + msgEl.value.trim() + '\n\nBest,\n' + name;
    return { subject: topic + ' (from your website)', body: body, name: name };
  }

  function copy(text) {
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(text);
    }
    // Fallback for older browsers / non-https preview.
    outputEl.value = text;
    outputEl.select();
    var ok = false;
    try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
    return ok ? Promise.resolve() : Promise.reject(new Error('copy failed'));
  }

  form.addEventListener('submit', function (e) {
    e.preventDefault();
    clearErrors();

    if (!nameEl.value.trim()) return showError('Please tell me your name.', nameEl);
    if (msgEl.value.trim().length < 5) return showError('Please write a short message.', msgEl);

    var m = compose();

    if (email) {
      window.location.href = 'mailto:' + email +
        '?subject=' + encodeURIComponent(m.subject) +
        '&body=' + encodeURIComponent(m.body);
      return;
    }

    var text = 'Subject: ' + m.subject + '\n\n' + m.body;
    outputEl.value = text;
    doneEl.hidden = false;
    // Start the copy while the click still counts as a user action, then open the tab.
    var copied = copy(text);
    window.open(profileUrl, '_blank', 'noopener');

    copied.then(function () {
      doneText.textContent = 'Copied! On my LinkedIn profile, press "Message" (or "Connect" and add a note) and paste.';
    }, function () {
      doneText.textContent = 'Your browser blocked automatic copying. Copy the text below, then paste it into a LinkedIn message to me.';
      outputEl.focus();
      outputEl.select();
    });
    doneEl.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  });

  copyBtn.addEventListener('click', function () {
    copy(outputEl.value).then(function () {
      copyBtn.textContent = 'Copied ✓';
      setTimeout(function () { copyBtn.textContent = 'Copy again'; }, 2000);
    }, function () {
      outputEl.focus();
      outputEl.select();
    });
  });
})();
