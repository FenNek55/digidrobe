// Minimal installability Service Worker for Digidrobe PWA.
// Purges legacy caches on activate and lets the browser's native HTTP stack
// handle all requests directly (preventing stale HTML/asset mismatches across rebuilds).

self.addEventListener('install', () => {
  self.skipWaiting()
})

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.map((key) => caches.delete(key))))
      .then(() => self.clients.claim()),
  )
})

self.addEventListener('fetch', () => {
  // Pass through natively to network / browser HTTP cache.
})
