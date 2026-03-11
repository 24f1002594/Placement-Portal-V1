const CACHE_PREFIX = 'placement-portal-shell-'
const CACHE_NAME = `${CACHE_PREFIX}v3`
const SHELL = ['/', '/index.html', '/offline.html', '/manifest.webmanifest', '/icons/icon-192.png', '/icons/icon-512.png']
const EXTERNAL_SHELL = [
  'https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css',
  'https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css',
  'https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap',
]

self.addEventListener('install', event => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE_NAME)
    await cache.addAll(SHELL)
    const html = await (await fetch('/index.html')).text()
    const buildAssets = [...html.matchAll(/(?:src|href)=["']([^"']+\.(?:js|css)(?:\?[^"']*)?)["']/g)]
      .map(match => new URL(match[1], self.location.origin).href)
      .filter(url => new URL(url).origin === self.location.origin)
    await Promise.allSettled(buildAssets.map(async url => {
      const response = await fetch(url)
      if (response.ok) await cache.put(url, response)
    }))
    await Promise.allSettled(EXTERNAL_SHELL.map(async url => {
      const request = new Request(url, { mode: 'no-cors' })
      const response = await fetch(request)
      if (response.ok || response.type === 'opaque') await cache.put(request, response)
    }))
  })())
  // Wait until the user chooses to reload so an active session is not interrupted.
})

self.addEventListener('message', event => {
  if (event.data?.type === 'SKIP_WAITING') self.skipWaiting()
})

self.addEventListener('activate', event => {
  event.waitUntil((async () => {
    const names = await caches.keys()
    await Promise.all(names.filter(name => name.startsWith(CACHE_PREFIX) && name !== CACHE_NAME).map(name => caches.delete(name)))
    await self.clients.claim()
  })())
})

self.addEventListener('fetch', event => {
  const request = event.request
  const url = new URL(request.url)
  if (request.method !== 'GET') return

  const staticHosts = ['cdn.jsdelivr.net', 'fonts.googleapis.com', 'fonts.gstatic.com']
  if (url.origin !== self.location.origin) {
    if (!staticHosts.includes(url.hostname) || !['style', 'font'].includes(request.destination)) return
    event.respondWith((async () => {
      try {
        const response = await fetch(request)
        if (response.ok || response.type === 'opaque') (await caches.open(CACHE_NAME)).put(request, response.clone())
        return response
      } catch { return (await caches.match(request)) || Response.error() }
    })())
    return
  }

  // API requests and JSON responses are never cached. Only the static app shell
  // and same-origin static assets are stored for offline loading.
  if (request.destination === 'document') {
    event.respondWith((async () => {
      try {
        const response = await fetch(request)
        if (response.ok) (await caches.open(CACHE_NAME)).put('/index.html', response.clone())
        return response
      } catch {
        return (await caches.match(request)) || (await caches.match('/index.html')) || (await caches.match('/offline.html')) || Response.error()
      }
    })())
    return
  }

  if (!['script', 'style', 'image', 'font'].includes(request.destination)) return
  if (!url.pathname.startsWith('/assets/') && !url.pathname.startsWith('/icons/')) return
  event.respondWith((async () => {
    const cache = await caches.open(CACHE_NAME)
    const cached = await cache.match(request)
    if (cached) return cached
    try {
      const response = await fetch(request)
      if (response.ok) await cache.put(request, response.clone())
      return response
    } catch { return Response.error() }
  })())
})
