/* Chuchoteur — service worker.
 *
 * Deux caches distincts, volontairement :
 *  - APP_CACHE : la coquille (html, js, css, icones), versionnee avec l'app ;
 *  - MODEL_CACHE : le modele de synthese (~134 Mo), versionne avec le MODELE.
 * Une mise a jour de l'application ne doit jamais retelecharger le modele.
 */
const APP_CACHE = 'chuchoteur-app-v1';
const MODEL_CACHE = 'chuchoteur-model-pocket-fr-q8-v1';

const APP_SHELL = [
  './index.html',
  './app.js',
  './styles.css',
  './manifest.webmanifest',
  './icon.svg',
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(APP_CACHE).then((cache) => cache.addAll(APP_SHELL))
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    (async () => {
      const keep = new Set([APP_CACHE, MODEL_CACHE]);
      const names = await caches.keys();
      await Promise.all(
        names.filter((name) => !keep.has(name)).map((name) => caches.delete(name))
      );
      await self.clients.claim();
    })()
  );
});

self.addEventListener('message', (event) => {
  if (event.data && event.data.type === 'SKIP_WAITING') {
    self.skipWaiting();
  }
});

self.addEventListener('fetch', (event) => {
  const request = event.request;
  if (request.method !== 'GET') return;

  const url = new URL(request.url);
  const isModel = url.pathname.endsWith('.gguf') || url.pathname.endsWith('.bin');

  if (isModel) {
    // La page gere elle-meme le telechargement (avec progression) : elle stocke
    // ensuite la reponse sous l'URL sans parametre. On laisse donc passer.
    if (url.searchParams.has('dl')) return;
    // Cache d'abord : le modele ne doit jamais repartir sur le reseau une fois stocke.
    event.respondWith(
      caches.open(MODEL_CACHE).then(async (cache) => {
        const hit = await cache.match(request);
        if (hit) return hit;
        const response = await fetch(request);
        if (response.ok) {
          await cache.put(request, response.clone());
        }
        return response;
      })
    );
    return;
  }

  if (url.origin !== self.location.origin) return;

  event.respondWith(
    caches.match(request).then((hit) => {
      if (hit) return hit;
      return fetch(request)
        .then((response) => {
          if (response.ok && response.type === 'basic') {
            const copy = response.clone();
            caches.open(APP_CACHE).then((cache) => cache.put(request, copy));
          }
          return response;
        })
        .catch(() =>
          request.mode === 'navigate' ? caches.match('./index.html') : Response.error()
        );
    })
  );
});
