// Keeps the offline page itself available. The vouchers are in the cache that desktop/plugin.js fills.

const CACHE = 'vouchers-offline-page'
const FILES = ['index.html', 'app.js', 'style.css', 'manifest.json', 'icon.png']

self.addEventListener('install', event => {
  event.waitUntil(caches.open(CACHE).then(cache => cache.addAll(FILES)).then(() => self.skipWaiting()))
})

self.addEventListener('activate', event => event.waitUntil(self.clients.claim()))

self.addEventListener('fetch', event => {
  const name = event.request.url.split(/[?#]/)[0].slice(self.registration.scope.length)
  if (event.request.method === 'GET' && FILES.includes(name)) {
    event.respondWith(cacheFirst(event, name))
  }
})

/** Answers from the cache at once and updates it in the background, for a shop with a bad connection. */
async function cacheFirst(event, name) {
  const cache = await caches.open(CACHE)
  const cached = await cache.match(name)
  const fresh = fetch(event.request).then(async response => {
    // After a logout, a login page answers in place of the file. It must not replace it.
    if (response.ok && !response.redirected) {
      await cache.put(name, response.clone())
    }
    return response
  })
  if (cached) {
    event.waitUntil(fresh.catch(() => {}))
    return cached
  }
  return fresh
}
