/* ForkPay approval page. Runs in the pop-up window opened by the checkout page. */
(function () {
  'use strict';

  const approve = document.querySelector('[data-testid="wallet-approve"]');
  const cancel = document.querySelector('[data-testid="wallet-cancel"]');
  const failure = document.querySelector('[data-testid="wallet-error"]');

  approve.addEventListener('click', async () => {
    approve.disabled = true;
    failure.hidden = true;
    try {
      const response = await fetch('/api/payments/wallet', {
        method: 'POST',
        headers: { Accept: 'application/json' },
        credentials: 'same-origin',
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error.message);
      if (window.opener) {
        window.opener.postMessage(
          { type: 'forkmart:payment-authorised', token: data.token, label: data.label },
          window.location.origin
        );
      }
      window.close();
    } catch (error) {
      failure.textContent = 'ForkPay could not approve this payment. Please try again.';
      failure.hidden = false;
      approve.disabled = false;
    }
  });

  cancel.addEventListener('click', () => window.close());
})();
