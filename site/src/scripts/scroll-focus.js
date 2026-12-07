// A code block wider than its column scrolls sideways. A scroller needs a tab stop so the keyboard can scroll it
// (WCAG 2.1.1), but a block that fits stays out of the tab order. Re-checked when the block's size changes.
(function () {
  var sync = function (pre) {
    if (pre.scrollWidth > pre.clientWidth) pre.setAttribute('tabindex', '0'); else pre.removeAttribute('tabindex');
  };
  var watch = new ResizeObserver(function (entries) { entries.forEach(function (e) { sync(e.target); }); });
  document.querySelectorAll('.expressive-code pre').forEach(function (pre) { sync(pre); watch.observe(pre); });
})();
