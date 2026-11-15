/* Card form. Runs INSIDE the payment iframe, not in the checkout page.
 *
 * On success it tells the page that embeds it, using window.postMessage. The
 * checkout page never sees the card number, only an opaque payment token.
 */
(function () {
  'use strict';

  const form = document.querySelector('[data-testid="card-form"]');
  const button = form.querySelector('button[type="submit"]');
  const failure = document.querySelector('[data-testid="card-error"]');
  const success = document.querySelector('[data-testid="card-status"]');

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    failure.hidden = success.hidden = true;
    button.disabled = true;
    button.textContent = 'Authorising…';

    const body = Object.fromEntries(new FormData(form).entries());
    try {
      const response = await fetch('/api/payments/card', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
        credentials: 'same-origin',
        body: JSON.stringify(body),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error.message);

      success.textContent = data.label + ' authorised.';
      success.hidden = false;
      window.parent.postMessage(
        { type: 'forkmart:payment-authorised', token: data.token, label: data.label },
        window.location.origin
      );
    } catch (error) {
      failure.textContent = error.message || 'We could not authorise this card. Please try again.';
      failure.hidden = false;
    } finally {
      button.disabled = false;
      button.textContent = 'Authorise card';
    }
  });
})();
