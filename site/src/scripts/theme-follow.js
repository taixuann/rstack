// theme-toggle.js wires the first toggle on the page. Starlight draws a second one in the mobile menu, so it clicks
// the first and copies its icon and the mode's name.
(function () {
  var all = [].slice.call(document.querySelectorAll('.theme-toggle'));
  if (all.length < 2 || window.themeFollowReady) return;
  window.themeFollowReady = true;
  var first = all[0];
  var sync = function () {
    all.slice(1).forEach(function (b) {
      b.dataset.mode = first.dataset.mode;
      b.querySelector('.theme-name').textContent = first.querySelector('.theme-name').textContent;
    });
  };
  all.slice(1).forEach(function (b) { b.addEventListener('click', function () { first.click(); }); });
  new MutationObserver(sync).observe(first, { attributes: true });
  sync();
})();
