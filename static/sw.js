self.addEventListener('install', (e) => {
  console.log('[Service Worker] Install');
});

self.addEventListener('fetch', (e) => {
  // Básico: Apenas permite que o app funcione
  e.respondWith(fetch(e.request));
});