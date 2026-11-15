/* Pickup points: find the nearest one using the browser's Geolocation API. */
(function () {
  'use strict';

  const button = document.querySelector('[data-testid="find-nearest"]');
  const result = document.querySelector('[data-testid="nearest-store"]');
  const stores = Array.from(document.querySelectorAll('[data-testid="store"]')).map((item) => ({
    name: item.dataset.name,
    lat: Number(item.dataset.lat),
    lng: Number(item.dataset.lng),
  }));

  /** Great-circle distance between two points on Earth, in kilometres (haversine formula). */
  function distanceKm(a, b) {
    const toRadians = (degrees) => (degrees * Math.PI) / 180;
    const earthRadiusKm = 6371;
    const dLat = toRadians(b.lat - a.lat);
    const dLng = toRadians(b.lng - a.lng);
    const h =
      Math.sin(dLat / 2) ** 2 +
      Math.cos(toRadians(a.lat)) * Math.cos(toRadians(b.lat)) * Math.sin(dLng / 2) ** 2;
    return 2 * earthRadiusKm * Math.asin(Math.sqrt(h));
  }

  function show(message) {
    result.textContent = message;
    result.hidden = false;
  }

  button.addEventListener('click', () => {
    if (!navigator.geolocation) {
      show('Your browser cannot share its location. Choose a pickup point from the list.');
      return;
    }
    show('Finding your location…');
    navigator.geolocation.getCurrentPosition(
      (position) => {
        const here = { lat: position.coords.latitude, lng: position.coords.longitude };
        const nearest = stores
          .map((store) => ({ store, km: distanceKm(here, store) }))
          .sort((a, b) => a.km - b.km)[0];
        show('Your nearest pickup point is ' + nearest.store.name + ' (' + Math.round(nearest.km) + ' km away).');
      },
      () => show('We could not get your location. Choose a pickup point from the list.'),
      { timeout: 5000 }
    );
  });
})();
