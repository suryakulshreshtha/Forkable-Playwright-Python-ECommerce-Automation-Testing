/* Product page: add to cart, wishlist toggle, lazily loaded reviews. */
(function () {
  'use strict';
  const { api, toast, setCartCount, escapeHtml } = window.ForkMart;

  const detail = document.querySelector('[data-testid="product-detail"]');
  const productId = Number(detail.dataset.productId);
  const productName = detail.dataset.productName;

  // ---- Add to cart ---------------------------------------------------------
  const form = document.querySelector('[data-testid="add-to-cart-form"]');
  const quantity = document.getElementById('quantity');
  const quantityError = document.querySelector('[data-testid="quantity-error"]');
  const maxQuantity = Number(quantity.max);

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    quantityError.textContent = '';
    quantity.removeAttribute('aria-invalid');

    const wanted = Number(quantity.value);
    if (!Number.isInteger(wanted) || wanted < 1 || wanted > maxQuantity) {
      quantity.setAttribute('aria-invalid', 'true');
      quantityError.textContent = 'Enter a quantity between 1 and ' + maxQuantity + '.';
      return;
    }

    const button = form.querySelector('button[type="submit"]');
    button.disabled = true;
    try {
      const cart = await api('/api/cart/items', {
        method: 'POST',
        body: { product_id: productId, quantity: wanted },
      });
      setCartCount(cart.item_count);
      toast('Added ' + wanted + ' × ' + productName + ' to your cart.');
    } catch (error) {
      // The server has the final say: stock may have run low since the page loaded.
      quantity.setAttribute('aria-invalid', 'true');
      quantityError.textContent = error.message;
    } finally {
      button.disabled = false;
    }
  });

  // ---- Wishlist (kept in this browser's localStorage) ----------------------
  const wishButton = document.querySelector('[data-testid="wishlist-toggle"]');
  const WISHLIST_KEY = 'forkmart.wishlist';

  function readWishlist() {
    try {
      return JSON.parse(window.localStorage.getItem(WISHLIST_KEY) || '[]');
    } catch (storageError) {
      return [];
    }
  }

  function showWishlistState(saved) {
    wishButton.setAttribute('aria-pressed', String(saved));
    wishButton.textContent = saved ? 'Saved to wishlist' : 'Save to wishlist';
  }

  showWishlistState(readWishlist().includes(productId));
  wishButton.addEventListener('click', () => {
    const saved = readWishlist();
    const index = saved.indexOf(productId);
    if (index === -1) saved.push(productId);
    else saved.splice(index, 1);
    try {
      window.localStorage.setItem(WISHLIST_KEY, JSON.stringify(saved));
    } catch (storageError) {
      /* ignore: the button still reflects the choice for this page view */
    }
    showWishlistState(index === -1);
  });

  // ---- Reviews (a slower call, made after the page is already usable) ------
  const section = document.querySelector('[data-testid="reviews"]');
  const loading = document.querySelector('[data-testid="reviews-loading"]');
  const summary = document.querySelector('[data-testid="reviews-summary"]');
  const list = document.querySelector('[data-testid="reviews-list"]');
  const empty = document.querySelector('[data-testid="reviews-empty"]');
  const failure = document.querySelector('[data-testid="reviews-error"]');

  async function loadReviews() {
    section.setAttribute('aria-busy', 'true');
    loading.hidden = false;
    summary.hidden = list.hidden = empty.hidden = failure.hidden = true;
    try {
      const data = await api('/api/products/' + productId + '/reviews');
      if (data.count === 0) {
        empty.hidden = false;
      } else {
        summary.textContent =
          data.count + (data.count === 1 ? ' review' : ' reviews') + ', average ' + data.average + ' out of 5';
        list.innerHTML = data.items
          .map(
            (review) =>
              '<li class="review" data-testid="review"><p><strong data-testid="review-author">' +
              escapeHtml(review.author) +
              '</strong> <span role="img" aria-label="' + review.rating + ' out of 5 stars">' +
              '★'.repeat(review.rating) +
              '</span></p><p data-testid="review-text">' + escapeHtml(review.text) + '</p></li>'
          )
          .join('');
        summary.hidden = list.hidden = false;
      }
    } catch (error) {
      failure.hidden = false;
    } finally {
      loading.hidden = true;
      section.setAttribute('aria-busy', 'false');
    }
  }

  document.querySelector('[data-testid="reviews-retry"]').addEventListener('click', loadReviews);
  loadReviews();
})();
