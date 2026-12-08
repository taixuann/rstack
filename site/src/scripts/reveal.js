// Fade the section parts in as they scroll into view. Nothing is hidden for a visitor who asks for less motion or whose browser lacks the observer.
(function () {
  if (matchMedia('(prefers-reduced-motion: reduce)').matches || !('IntersectionObserver' in window)) return;
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } });
  }, { rootMargin: '0px 0px -8% 0px' });
  document.documentElement.classList.add('js');
  [].slice.call(document.querySelectorAll('.rv')).forEach(function (el) {
    if (el.getBoundingClientRect().top < innerHeight) el.classList.add('in'); else io.observe(el);
  });
})();
