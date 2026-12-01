/* Chuchoteur — service worker.
 *
 * Deux caches distincts, volontairement :
 *  - APP_CACHE : la coquille (html, js, css, icones), versionnee avec l'app ;
 *  - MODEL_CACHE : le modele de synthese (~134 Mo), versionne avec le MODELE.
 * Une mise a jour de l'application ne doit jamais retelecharger le modele.
 *
 * REGLE : incrementer APP_CACHE a chaque mise en ligne de l'application.
 * Ne jamais incrementer MODEL_CACHE sans changer reellement de modele.
 */
const APP_CACHE = 'chuchoteur-app-v6';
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
  // Une nouvelle version prend la main tout de suite : sans cela on continue de
  // servir l'ancienne coquille jusqu'a la fermeture de tous les onglets.
  self.skipWaiting();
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

  // Navigation : reseau d'abord, pour qu'une nouvelle version de l'application
  // soit visible des le premier rechargement ; cache seulement hors ligne.
  if (request.mode === 'navigate') {
    event.respondWith(
      (async () => {
        try {
          const response = await fetch(request);
          if (response.ok) {
            const cache = await caches.open(APP_CACHE);
            await cache.put('./index.html', response.clone());
          }
          return response;
        } catch {
          return (await caches.match('./index.html')) || Response.error();
        }
      })()
    );
    return;
  }

  // Scripts et styles : reseau d'abord. En developpement, une modification doit
  // etre visible des le premier rechargement ; hors ligne, on retombe sur le cache.
  if (/\.(?:js|css)$/.test(url.pathname)) {
    event.respondWith(
      (async () => {
        try {
          const response = await fetch(request);
          if (response.ok) {
            const cache = await caches.open(APP_CACHE);
            await cache.put(request, response.clone());
          }
          return response;
        } catch {
          return (await caches.match(request)) || Response.error();
        }
      })()
    );
    return;
  }

  // Autres ressources : cache d'abord, puis mise a jour en arriere-plan
  // (stale-while-revalidate) : la page reste rapide et se met a jour au passage.
  event.respondWith(
    caches.match(request).then((hit) => {
      const reseau = fetch(request)
        .then(async (response) => {
          if (response.ok && response.type === 'basic') {
            const cache = await caches.open(APP_CACHE);
            await cache.put(request, response.clone());
          }
          return response;
        })
        .catch(() => hit || Response.error());
      return hit || reseau;
    })
  );
});
