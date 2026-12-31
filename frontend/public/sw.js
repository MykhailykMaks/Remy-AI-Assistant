// Service Worker for Remy PWA
const CACHE_NAME = 'remy-v0.4-rc.1-private-config';
const STATIC_ASSETS = ['/', '/index.html', '/quick.html', '/remy-icon.svg'];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(STATIC_ASSETS))
  );
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

self.addEventListener('fetch', (event) => {
  if (event.request.method !== 'GET' || new URL(event.request.url).pathname.startsWith('/api/')) return
  // Network first — завжди отримуємо свіжий контент
  event.respondWith(
    fetch(event.request).catch(() => caches.match(event.request))
  );
});
