// A project state in the docs sidebar (explore, design, ...) groups its playbooks and is a label, not a control:
// it stays open, takes no focus and ignores Enter and Space, which would collapse it with no caret to bring it back.
(function () {
  document.querySelectorAll('.sidebar-content ul ul details > summary').forEach(function (summary) {
    summary.tabIndex = -1;
    summary.parentElement.open = true;
    summary.addEventListener('click', function (e) { e.preventDefault(); });
    summary.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') e.preventDefault(); });
  });
})();
