// Auto follows the system; Light and Dark are stored. Starlight reads the same key, with '' meaning auto.
(function () {
  var btn = document.querySelector('.theme-toggle');
  if (!btn) return;
  var KEY = 'starlight-theme', ORDER = ['auto', 'light', 'dark'];
  var names = JSON.parse(btn.dataset.names), label = btn.dataset.label;
  var dark = matchMedia('(prefers-color-scheme: dark)');
  var mode = 'auto';
  try { var saved = localStorage.getItem(KEY); if (saved === 'light' || saved === 'dark') mode = saved; } catch (e) {}
  var apply = function () {
    document.documentElement.dataset.theme = mode === 'auto' ? (dark.matches ? 'dark' : 'light') : mode;
    btn.dataset.mode = mode;
    btn.querySelector('.theme-name').textContent = names[mode];
    btn.setAttribute('aria-label', label.replace('{mode}', names[mode]));
  };
  apply();
  btn.addEventListener('click', function () {
    mode = ORDER[(ORDER.indexOf(mode) + 1) % ORDER.length];
    try { localStorage.setItem(KEY, mode === 'auto' ? '' : mode); } catch (e) {}
    apply();
  });
  dark.addEventListener('change', function () { if (mode === 'auto') apply(); });
})();
