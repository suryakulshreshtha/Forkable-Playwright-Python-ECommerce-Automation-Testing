/* Cart page: draws the cart from the API and keeps it in step with every change. */
(function () {
  'use strict';
  const { api, money, escapeHtml, setCartCount } = window.ForkMart;

  const root = document.querySelector('[data-testid="cart"]');
  const loading = document.querySelector('[data-testid="cart-loading"]');
  const emptyState = document.querySelector('[data-testid="cart-empty"]');
  const content = document.querySelector('[data-testid="cart-content"]');
  const lines = document.querySelector('[data-testid="cart-lines"]');
  const cartError = document.querySelector('[data-testid="cart-error"]');
  const promoForm = document.querySelector('[data-testid="promo-form"]');
  const promoInput = document.getElementById('promo-code');
  const promoMessage = document.querySelector('[data-testid="promo-message"]');
  const removePromo = document.querySelector('[data-testid="remove-promo"]');
  const discountRow = document.querySelector('[data-testid="discount-row"]');
  const shippingNote = document.querySelector('[data-testid="free-shipping-note"]');

  function setText(testId, text) {
    document.querySelector('[data-testid="' + testId + '"]').textContent = text;
  }

  function showError(message) {
    cartError.textContent = message;
    cartError.hidden = !message;
  }

  function render(cart) {
    loading.hidden = true;
    setCartCount(cart.item_count);
    const isEmpty = cart.lines.length === 0;
    emptyState.hidden = !isEmpty;
    content.hidden = isEmpty;
    if (isEmpty) return;

    lines.innerHTML = cart.lines
      .map((line) => {
        const name = escapeHtml(line.name);
        return (
          '<tr data-testid="cart-line" data-product-id="' + line.product_id + '">' +
          '<th scope="row"><a href="' + escapeHtml(line.url) + '">' + name + '</a></th>' +
          '<td data-testid="unit-price">' + money(line.unit_price) + '</td>' +
          '<td><div class="stepper">' +
          '<button type="button" data-action="decrease" aria-label="Decrease quantity of ' + name + '"' +
          (line.quantity <= 1 ? ' disabled' : '') + '>−</button>' +
          '<input type="number" min="1" max="10" step="1" value="' + line.quantity + '"' +
          ' data-testid="line-quantity" aria-label="Quantity of ' + name + '">' +
          '<button type="button" data-action="increase" aria-label="Increase quantity of ' + name + '">+</button>' +
          '</div></td>' +
          '<td data-testid="line-total">' + money(line.line_total) + '</td>' +
          '<td><button type="button" class="link-button" data-action="remove" aria-label="Remove ' + name +
          ' from cart">Remove</button></td></tr>'
        );
      })
      .join('');

    const totals = cart.totals;
    setText('subtotal', money(totals.subtotal));
    discountRow.hidden = Number(totals.discount) === 0;
    setText('discount', '-' + money(totals.discount));
    setText('shipping', Number(totals.shipping) === 0 ? 'Free' : money(totals.shipping));
    setText('total', money(totals.total));

    shippingNote.textContent =
      Number(totals.free_shipping_gap) > 0
        ? 'Spend ' + money(totals.free_shipping_gap) + ' more for free standard delivery.'
        : '';

    promoMessage.className = 'form-message' + (totals.promo_code && totals.promo_applied ? ' ok' : '');
    promoMessage.textContent = totals.promo_code ? totals.promo_message : '';
    removePromo.hidden = !totals.promo_code;
  }

  /**
   * Run one change against the API, then redraw from the server's answer.
   * aria-busy is "true" from the first line until the redraw is complete, so
   * assistive technology (and tests) can tell when the cart has settled.
   */
  async function change(request, errorMessage = '') {
    root.setAttribute('aria-busy', 'true');
    showError(errorMessage);
    try {
      render(await request());
    } catch (error) {
      showError(error.message);
      try {
        render(await api('/api/cart')); // put the page back in step with the server
      } catch (secondError) {
        loading.hidden = true;
      }
    } finally {
      root.setAttribute('aria-busy', 'false');
    }
  }

  function productIdOf(element) {
    return Number(element.closest('[data-testid="cart-line"]').dataset.productId);
  }

  function setQuantity(productId, quantity) {
    return change(() =>
      api('/api/cart/items/' + productId, { method: 'PATCH', body: { quantity } })
    );
  }

  lines.addEventListener('click', (event) => {
    const button = event.target.closest('button[data-action]');
    if (!button) return;
    const productId = productIdOf(button);
    const input = button.closest('tr').querySelector('[data-testid="line-quantity"]');
    const quantity = Number(input.value);
    if (button.dataset.action === 'remove') {
      change(() => api('/api/cart/items/' + productId, { method: 'DELETE' }));
    } else if (button.dataset.action === 'increase') {
      setQuantity(productId, quantity + 1);
    } else if (button.dataset.action === 'decrease' && quantity > 1) {
      setQuantity(productId, quantity - 1);
    }
  });

  lines.addEventListener('change', (event) => {
    if (!event.target.matches('[data-testid="line-quantity"]')) return;
    const quantity = Number(event.target.value);
    if (!Number.isInteger(quantity) || quantity < 1) {
      // Redraw the last valid quantity and explain why.
      change(() => api('/api/cart'), 'Quantity must be a whole number of at least 1.');
      return;
    }
    setQuantity(productIdOf(event.target), quantity);
  });

  document.querySelector('[data-testid="empty-cart"]').addEventListener('click', () => {
    // window.confirm() opens a native browser dialog. Playwright dismisses
    // dialogs by default, so a test must register a handler to accept it.
    if (window.confirm('Remove every item from your cart?')) {
      change(() => api('/api/cart', { method: 'DELETE' }));
    }
  });

  promoForm.addEventListener('submit', async (event) => {
    event.preventDefault();
    root.setAttribute('aria-busy', 'true');
    showError('');
    try {
      render(await api('/api/cart/promo', { method: 'POST', body: { code: promoInput.value } }));
      promoInput.value = '';
    } catch (error) {
      promoMessage.className = 'form-message error';
      promoMessage.textContent = error.message;
    } finally {
      root.setAttribute('aria-busy', 'false');
    }
  });

  removePromo.addEventListener('click', () => {
    change(() => api('/api/cart/promo', { method: 'DELETE' }));
  });

  change(() => api('/api/cart'));
})();
