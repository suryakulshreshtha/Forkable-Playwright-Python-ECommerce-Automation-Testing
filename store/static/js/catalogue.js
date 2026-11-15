/* Catalogue page: search, filter, sort and paginate without reloading the page.
 *
 * The filters live in the address bar (?q=mug&sort=price-asc), so a filtered
 * view can be bookmarked, shared, and opened directly by a test.
 */
(function () {
  'use strict';
  const { api, renderCard } = window.ForkMart;

  const search = document.getElementById('search');
  const category = document.getElementById('category');
  const sort = document.getElementById('sort');
  const inStock = document.getElementById('in-stock');
  const clear = document.querySelector('[data-testid="clear-filters"]');
  const grid = document.querySelector('[data-testid="product-grid"]');
  const count = document.querySelector('[data-testid="result-count"]');
  const noResults = document.querySelector('[data-testid="no-results"]');
  const failure = document.querySelector('[data-testid="catalogue-error"]');
  const prev = document.querySelector('[data-testid="prev-page"]');
  const next = document.querySelector('[data-testid="next-page"]');
  const pageStatus = document.querySelector('[data-testid="page-status"]');

  const SEARCH_DEBOUNCE_MS = 300;
  let page = 1;
  let pages = 1;
  let latestRequest = 0;
  let debounceTimer = null;

  function readAddressBar() {
    const params = new URLSearchParams(window.location.search);
    search.value = params.get('q') || '';
    category.value = params.get('category') || '';
    sort.value = params.get('sort') || 'featured';
    if (!sort.value) sort.value = 'featured';
    inStock.checked = params.get('in_stock') === '1';
    page = Math.max(1, parseInt(params.get('page') || '1', 10) || 1);
  }

  function currentQuery() {
    const params = new URLSearchParams();
    if (search.value.trim()) params.set('q', search.value.trim());
    if (category.value) params.set('category', category.value);
    if (sort.value && sort.value !== 'featured') params.set('sort', sort.value);
    if (inStock.checked) params.set('in_stock', '1');
    if (page > 1) params.set('page', String(page));
    return params;
  }

  async function load() {
    const requestNumber = ++latestRequest;
    const params = currentQuery();
    const query = params.toString();
    window.history.replaceState(null, '', query ? '?' + query : window.location.pathname);

    grid.setAttribute('aria-busy', 'true');
    failure.hidden = true;
    try {
      const data = await api('/api/products' + (query ? '?' + query : ''));
      // If the shopper typed again while we waited, a newer request is in
      // flight. Drop this stale answer instead of drawing it over the new one.
      if (requestNumber !== latestRequest) return;

      pages = data.pages;
      grid.replaceChildren(...data.items.map(renderCard));
      noResults.hidden = data.total !== 0;
      count.textContent = data.total + (data.total === 1 ? ' product' : ' products');
      pageStatus.textContent = 'Page ' + data.page + ' of ' + data.pages;
      prev.disabled = data.page <= 1;
      next.disabled = data.page >= data.pages;
    } catch (error) {
      if (requestNumber !== latestRequest) return;
      grid.replaceChildren();
      count.textContent = '';
      failure.textContent = 'We could not load the products. ' + error.message;
      failure.hidden = false;
    } finally {
      if (requestNumber === latestRequest) grid.setAttribute('aria-busy', 'false');
    }
  }

  function filtersChanged() {
    page = 1;
    load();
  }

  search.addEventListener('input', () => {
    window.clearTimeout(debounceTimer);
    debounceTimer = window.setTimeout(filtersChanged, SEARCH_DEBOUNCE_MS);
  });
  document.querySelector('[data-testid="filters"]').addEventListener('submit', (event) => {
    event.preventDefault(); // Enter in the search box searches immediately
    window.clearTimeout(debounceTimer);
    filtersChanged();
  });
  category.addEventListener('change', filtersChanged);
  sort.addEventListener('change', filtersChanged);
  inStock.addEventListener('change', filtersChanged);
  clear.addEventListener('click', () => {
    search.value = '';
    category.value = '';
    sort.value = 'featured';
    inStock.checked = false;
    filtersChanged();
  });
  prev.addEventListener('click', () => {
    if (page > 1) {
      page -= 1;
      load();
    }
  });
  next.addEventListener('click', () => {
    if (page < pages) {
      page += 1;
      load();
    }
  });

  readAddressBar();
  load();
})();
