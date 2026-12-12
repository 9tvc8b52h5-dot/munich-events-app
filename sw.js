const CACHE = 'munich-v1';
const LOCAL = ['./', 'index.html', 'manifest.json', 'icon.png', 'events.json'];

self.addEventListener('install', e => {
  self.skipWaiting();
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(LOCAL)));
});

self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));

// Network first, so the daily update shows up; the saved copy is for offline use.
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET' || new URL(e.request.url).origin !== location.origin) return;
  e.respondWith((async () => {
    const cache = await caches.open(CACHE);
    try {
      const fresh = await fetch(e.request);
      if (fresh.ok) await cache.put(e.request, fresh.clone());
      return fresh;
    } catch (err) {
      return (await cache.match(e.request, { ignoreSearch: true })) || Response.error();
    }
  })());
});
