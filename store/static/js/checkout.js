/* Checkout page: live order summary, payment authorisation, placing the order. */
(function () {
  'use strict';
  const { api, money, escapeHtml } = window.ForkMart;

  const form = document.querySelector('[data-testid="checkout-form"]');
  const formError = document.querySelector('[data-testid="checkout-error"]');
  const summary = document.querySelector('[data-testid="order-summary"]');
  const summaryLines = document.querySelector('[data-testid="summary-lines"]');
  const discountRow = document.querySelector('[data-testid="discount-row"]');
  const promoNote = document.querySelector('[data-testid="promo-note"]');
  const paymentStatus = document.querySelector('[data-testid="payment-status"]');
  const tokenInput = form.querySelector('input[name="payment_token"]');
  const country = document.getElementById('country');
  const FIELDS = ['email', 'full_name', 'address_line1', 'city', 'postcode', 'country'];

  function setText(testId, text) {
    summary.querySelector('[data-testid="' + testId + '"]').textContent = text;
  }

  function shippingMethod() {
    return form.querySelector('input[name="shipping_method"]:checked').value;
  }

  function quoteQuery() {
    const params = new URLSearchParams({ shipping_method: shippingMethod() });
    if (country.value) params.set('country', country.value);
    return params.toString();
  }

  // ---- Order summary: re-priced whenever country or delivery method changes
  let latestQuote = 0;
  async function refreshSummary() {
    const requestNumber = ++latestQuote;
    summary.setAttribute('aria-busy', 'true');
    try {
      const cart = await api('/api/cart?' + quoteQuery());
      if (requestNumber !== latestQuote) return;
      const totals = cart.totals;
      summaryLines.innerHTML = cart.lines
        .map(
          (line) =>
            '<li data-testid="summary-line">' + line.quantity + ' × ' + escapeHtml(line.name) +
            ' <span>' + money(line.line_total) + '</span></li>'
        )
        .join('');
      setText('subtotal', money(totals.subtotal));
      discountRow.hidden = Number(totals.discount) === 0;
      setText('discount', '-' + money(totals.discount));
      setText('shipping', Number(totals.shipping) === 0 ? 'Free' : money(totals.shipping));
      setText('tax', totals.country ? money(totals.tax) : 'Choose a country');
      setText('total', money(totals.total));
      promoNote.textContent = totals.promo_code ? totals.promo_message : '';
    } catch (error) {
      if (requestNumber === latestQuote) showFormError(error.message);
    } finally {
      if (requestNumber === latestQuote) summary.setAttribute('aria-busy', 'false');
    }
  }

  country.addEventListener('change', refreshSummary);
  form.querySelectorAll('input[name="shipping_method"]').forEach((radio) => {
    radio.addEventListener('change', refreshSummary);
  });

  // ---- Payment: the card iframe and the wallet pop-up both report back with
  // window.postMessage. Only messages from our own origin are trusted.
  window.addEventListener('message', (event) => {
    if (event.origin !== window.location.origin) return;
    const data = event.data || {};
    if (data.type !== 'forkmart:payment-authorised') return;
    tokenInput.value = data.token;
    paymentStatus.textContent = data.label + ' authorised.';
    paymentStatus.classList.add('ok');
  });

  document.querySelector('[data-testid="wallet-button"]').addEventListener('click', () => {
    window.open('/payment/wallet?' + quoteQuery(), 'forkpay', 'width=420,height=520');
  });

  // ---- Validation messages --------------------------------------------------
  function showFormError(message) {
    formError.textContent = message;
    formError.hidden = !message;
  }

  function showFieldErrors(fields) {
    FIELDS.forEach((name) => {
      const input = document.getElementById(name);
      const message = document.getElementById(name + '-error');
      const problem = fields[name] || '';
      message.textContent = problem;
      if (problem) input.setAttribute('aria-invalid', 'true');
      else input.removeAttribute('aria-invalid');
    });
  }

  // ---- Place the order ------------------------------------------------------
  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    showFormError('');
    showFieldErrors({});

    const body = { shipping_method: shippingMethod(), payment_token: tokenInput.value };
    FIELDS.forEach((name) => {
      body[name] = document.getElementById(name).value;
    });

    const button = form.querySelector('button[type="submit"]');
    button.disabled = true;
    button.textContent = 'Placing order…';
    try {
      const data = await api('/api/orders', { method: 'POST', body });
      window.location.assign('/orders/' + encodeURIComponent(data.order.id));
    } catch (error) {
      showFieldErrors(error.fields || {});
      showFormError(error.message);
      if (error.code === 'payment_required') {
        // A token can only be used once; ask for a fresh authorisation.
        tokenInput.value = '';
        paymentStatus.textContent = 'No payment method authorised yet.';
        paymentStatus.classList.remove('ok');
      }
      button.disabled = false;
      button.textContent = 'Place order';
    }
  });

  refreshSummary();
})();
