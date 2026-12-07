// Copies the page's source link. The button stays hidden when the browser has no clipboard. The label is a live
// region, so the result is announced; when the copy is refused the link is shown, selected, to copy by hand.
(function () {
  var btn = document.querySelector('.copy-page');
  if (!btn || !navigator.clipboard) return;
  btn.hidden = false;
  var label = btn.querySelector('.copy-label'), was = label.textContent, box;
  btn.addEventListener('click', function () {
    navigator.clipboard.writeText(btn.dataset.href).then(function () {
      label.textContent = btn.dataset.done;
      setTimeout(function () { label.textContent = was; }, 2000);
    }).catch(function () {
      label.textContent = btn.dataset.failed;
      if (!box) {
        box = document.createElement('input');
        box.readOnly = true;
        box.className = 'copy-url';
        box.value = btn.dataset.href;
        box.size = box.value.length;
        box.setAttribute('aria-label', was);
        btn.after(box);
      }
      box.focus();
      box.select();
    });
  });
})();
