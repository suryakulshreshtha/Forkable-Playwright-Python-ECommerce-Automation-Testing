/* Home page: flash-offer countdown, recommendations, optional promo pop-up. */
(function () {
  'use strict';
  const { api, renderCard } = window.ForkMart;

  // ---- Countdown: ten minutes from the moment the page loads --------------
  // It reads the clock on every tick, so Playwright's Clock API can fast-forward it.
  const OFFER_SECONDS = 10 * 60;
  const status = document.querySelector('[data-testid="flash-status"]');
  const startedAt = Date.now();

  function tick() {
    const countdown = document.querySelector('[data-testid="flash-countdown"]');
    const remaining = OFFER_SECONDS - Math.floor((Date.now() - startedAt) / 1000);
    if (remaining <= 0) {
      status.textContent = 'This offer has ended.';
      window.clearInterval(timer);
      return;
    }
    const minutes = String(Math.floor(remaining / 60)).padStart(2, '0');
    const seconds = String(remaining % 60).padStart(2, '0');
    if (countdown) countdown.textContent = minutes + ':' + seconds;
  }
  const timer = window.setInterval(tick, 1000);

  // ---- Recommendations: loaded after the page, from a slower service ------
  const section = document.querySelector('[data-testid="recommendations"]');
  const loading = document.querySelector('[data-testid="recommendations-loading"]');
  const list = document.querySelector('[data-testid="recommendations-list"]');
  const failure = document.querySelector('[data-testid="recommendations-error"]');

  api('/api/recommendations')
    .then((data) => {
      data.items.forEach((product) => list.append(renderCard(product)));
      list.hidden = false;
    })
    .catch(() => {
      failure.hidden = false;
    })
    .finally(() => {
      loading.hidden = true;
      section.setAttribute('aria-busy', 'false');
    });

  // ---- Promo pop-up: only when the address contains ?promo=1 --------------
  // An overlay that appears "whenever it likes" is a classic source of flaky
  // tests. Module 09 uses this one to practise handling them.
  const modal = document.querySelector('[data-testid="promo-modal"]');
  if (new URLSearchParams(window.location.search).get('promo') === '1') {
    window.setTimeout(() => {
      modal.hidden = false;
      modal.querySelector('[data-testid="promo-close"]').focus();
    }, 600);
  }
  modal.querySelector('[data-testid="promo-close"]').addEventListener('click', () => {
    modal.hidden = true;
  });
})();
