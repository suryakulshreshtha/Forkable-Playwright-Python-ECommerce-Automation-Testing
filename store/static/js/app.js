/* ForkMart shared browser code. Plain JavaScript: no framework, no build step.
 *
 * Everything shared between pages hangs off one global object, window.ForkMart.
 */
(function () {
  'use strict';

  const moneyFormat = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' });

  /** "14.5" or 14.5 -> "$14.50" */
  function money(value) {
    return moneyFormat.format(Number(value));
  }

  /** Make a string safe to place inside HTML. */
  function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = String(text);
    return div.innerHTML;
  }

  /**
   * Call the REST API. Resolves with the parsed JSON body; rejects with an
   * Error carrying .status, .code and .fields from the API's error envelope.
   */
  async function api(path, options = {}) {
    const init = {
      method: options.method || 'GET',
      headers: { Accept: 'application/json' },
      credentials: 'same-origin',
    };
    if (options.body !== undefined) {
      init.headers['Content-Type'] = 'application/json';
      init.body = JSON.stringify(options.body);
    }

    let response;
    try {
      response = await fetch(path, init);
    } catch (networkError) {
      const error = new Error('We could not reach ForkMart. Check your connection and try again.');
      error.status = 0;
      error.code = 'network_error';
      error.fields = {};
      throw error;
    }

    let data = null;
    if (response.status !== 204) {
      try {
        data = await response.json();
      } catch (parseError) {
        data = null;
      }
    }
    if (!response.ok) {
      const details = (data && data.error) || {};
      const error = new Error(details.message || 'Something went wrong. Please try again.');
      error.status = response.status;
      error.code = details.code || 'unknown_error';
      error.fields = details.fields || {};
      throw error;
    }
    return data;
  }

  /** Show a short message in the corner of the screen for five seconds. */
  function toast(message, kind = 'success') {
    const region = document.getElementById('toasts');
    if (!region) return;
    const item = document.createElement('div');
    item.className = 'toast toast-' + kind;
    item.setAttribute('data-testid', 'toast');
    item.setAttribute('role', kind === 'error' ? 'alert' : 'status');

    const text = document.createElement('span');
    text.textContent = message;
    const close = document.createElement('button');
    close.type = 'button';
    close.setAttribute('aria-label', 'Dismiss notification');
    close.textContent = '×';
    close.addEventListener('click', () => item.remove());

    item.append(text, close);
    region.append(item);
    window.setTimeout(() => item.remove(), 5000);
  }

  /** Update the cart badge in the header. */
  function setCartCount(count) {
    document.querySelectorAll('[data-testid="cart-count"]').forEach((badge) => {
      badge.textContent = String(count);
    });
    document.querySelectorAll('[data-testid="cart-link"]').forEach((link) => {
      link.setAttribute('aria-label', 'Cart, ' + count + ' item' + (count === 1 ? '' : 's'));
    });
  }

  function stockClass(product) {
    if (product.stock <= 0) return 'stock-out';
    return product.stock <= 5 ? 'stock-low' : 'stock-in';
  }

  /** Build one product tile. Mirrors the product_card macro in _macros.html. */
  function renderCard(product) {
    const name = escapeHtml(product.name);
    const item = document.createElement('li');
    item.className = 'card';
    item.setAttribute('data-testid', 'product-card');
    item.setAttribute('data-product-id', String(product.id));
    item.innerHTML =
      '<a class="card-link" href="' + escapeHtml(product.url) + '">' +
      '<img src="' + escapeHtml(product.image) + '" alt="" width="320" height="200">' +
      '<h3 class="card-title" data-testid="product-name">' + name + '</h3></a>' +
      '<p class="card-meta"><span data-testid="product-category">' + escapeHtml(product.category) + '</span> ' +
      '<span role="img" aria-label="Rated ' + product.rating + ' out of 5">★ ' + product.rating + '</span></p>' +
      '<p class="price" data-testid="product-price">' + money(product.price) + '</p>' +
      '<p class="stock ' + stockClass(product) + '" data-testid="stock-label">' + escapeHtml(product.stock_label) + '</p>' +
      '<button type="button" class="button" data-add-to-cart data-product-id="' + product.id + '"' +
      ' data-product-name="' + name + '" aria-label="Add ' + name + ' to cart"' +
      (product.in_stock ? '' : ' disabled') + '>Add to cart</button>';
    return item;
  }

  window.ForkMart = { api, money, escapeHtml, toast, setCartCount, renderCard };

  // ---- "Add to cart" buttons on product tiles (any page) ------------------
  document.addEventListener('click', async (event) => {
    const button = event.target.closest('[data-add-to-cart]');
    if (!button) return;
    button.disabled = true;
    try {
      const cart = await api('/api/cart/items', {
        method: 'POST',
        body: { product_id: Number(button.dataset.productId), quantity: 1 },
      });
      setCartCount(cart.item_count);
      toast('Added ' + button.dataset.productName + ' to your cart.');
    } catch (error) {
      toast(error.message, 'error');
    } finally {
      button.disabled = false;
    }
  });

  document.addEventListener('DOMContentLoaded', () => {
    // ---- Mobile navigation ------------------------------------------------
    const toggle = document.querySelector('.nav-toggle');
    const nav = document.getElementById('site-nav');
    if (toggle && nav) {
      toggle.addEventListener('click', () => {
        const open = nav.classList.toggle('open');
        toggle.setAttribute('aria-expanded', String(open));
      });
    }

    // ---- Cookie notice (remembered in localStorage) -----------------------
    const notice = document.querySelector('[data-testid="cookie-notice"]');
    if (notice) {
      let dismissed = false;
      try {
        dismissed = window.localStorage.getItem('forkmart.cookie-notice') === 'dismissed';
      } catch (storageError) {
        dismissed = false;
      }
      notice.hidden = dismissed;
      notice.querySelector('[data-testid="cookie-dismiss"]').addEventListener('click', () => {
        notice.hidden = true;
        try {
          window.localStorage.setItem('forkmart.cookie-notice', 'dismissed');
        } catch (storageError) {
          /* private browsing: the notice simply returns on the next page */
        }
      });
    }

    // ---- Newsletter sign-up -----------------------------------------------
    const form = document.querySelector('[data-testid="newsletter-form"]');
    if (form) {
      const input = form.querySelector('input[name="email"]');
      const message = form.querySelector('[data-testid="newsletter-message"]');
      form.addEventListener('submit', async (event) => {
        event.preventDefault();
        message.textContent = '';
        input.removeAttribute('aria-invalid');
        try {
          const data = await api('/api/newsletter', { method: 'POST', body: { email: input.value } });
          message.className = 'form-message ok';
          message.textContent = data.message;
          form.reset();
        } catch (error) {
          input.setAttribute('aria-invalid', 'true');
          message.className = 'form-message error';
          message.textContent = error.message;
        }
      });
    }
  });
})();
