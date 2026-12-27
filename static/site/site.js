(() => {
  const burger = document.querySelector('.burger');
  const nav = document.getElementById('nav');
  const setOpen = open => {
    nav.classList.toggle('open', open);
    burger.setAttribute('aria-expanded', open);
    burger.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
    document.body.style.overflow = open ? 'hidden' : '';
  };
  const isOpen = () => burger.getAttribute('aria-expanded') === 'true';
  burger.addEventListener('click', () => setOpen(!isOpen()));
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && isOpen()) { setOpen(false); burger.focus(); }
  });
  matchMedia('(min-width: 961px)').addEventListener('change', () => setOpen(false));

  const seen = new IntersectionObserver(entries => entries.forEach(entry => {
    if (entry.isIntersecting) { entry.target.classList.add('seen'); seen.unobserve(entry.target); }
  }), { rootMargin: '0px 0px -40px 0px' });
  document.querySelectorAll('.reveal').forEach(el => seen.observe(el));

  document.querySelectorAll('form').forEach(form => form.addEventListener('submit', () => {
    const button = form.querySelector('[type=submit]');
    button.disabled = true;
    button.textContent = 'Sending';
  }));
  // A page restored by the back button should not keep a disabled button.
  addEventListener('pageshow', e => { if (e.persisted) location.reload(); });

  const invalid = document.querySelector('[aria-invalid=true]');
  if (invalid) invalid.focus();
})();
