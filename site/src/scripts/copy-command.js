var btn = document.querySelector('.hostpick .copy');
btn.addEventListener('click', function () {
  var picked = document.querySelector('.hostpick input:checked');
  var text = document.getElementById(picked.id.replace('host-', 'cmd-')).textContent;
  var status = document.getElementById('copy-status');
  var done = function (msg) { status.textContent = msg; setTimeout(function () { status.textContent = ''; }, 2500); };
  if (navigator.clipboard) navigator.clipboard.writeText(text).then(function () { done(btn.dataset.copied); }, function () { done(btn.dataset.failed); });
  else done(btn.dataset.failed);
});
