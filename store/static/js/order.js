/* Order page: show the order date in the shopper's own locale and time zone,
 * and let the shopper cancel an order that has not shipped yet.
 */
(function () {
  'use strict';
  const { api } = window.ForkMart;

  // The server sends the date as UTC. The browser formats it for the visitor,
  // in the visitor's own language and time zone. Module 18 emulates different
  // locales and time zones to test this.
  const placed = document.querySelector('[data-testid="order-date"]');
  if (placed) {
    const when = new Date(placed.getAttribute('datetime'));
    placed.textContent = new Intl.DateTimeFormat(navigator.language, {
      dateStyle: 'long',
      timeStyle: 'short',
    }).format(when);
  }

  const cancel = document.querySelector('[data-testid="cancel-order"]');
  const failure = document.querySelector('[data-testid="order-error"]');
  if (cancel) {
    cancel.addEventListener('click', async () => {
      if (!window.confirm('Cancel this order? This cannot be undone.')) return;
      cancel.disabled = true;
      try {
        await api('/api/orders/' + encodeURIComponent(cancel.dataset.orderId) + '/cancel', { method: 'POST' });
        window.location.reload();
      } catch (error) {
        failure.textContent = error.message;
        failure.hidden = false;
        cancel.disabled = false;
      }
    });
  }
})();
