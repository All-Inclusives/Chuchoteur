/* Chuchoteur — service worker.
 *
 * Deux familles de caches, volontairement separees :
 *  - APP_CACHE (« chuchoteur-app-* ») : la coquille, versionnee avec l'app ;
 *  - les caches du moteur (« tts-model-* ») : modele et voix, geres par le
 *    worker du moteur. On n'y touche jamais depuis ici.
 *
 * REGLE : incrementer APP_CACHE a chaque mise en ligne de l'application.
 * Une mise a jour de l'app ne doit jamais faire retélécharger le modele.
 */
const APP_CACHE = 'chuchoteur-app-v9';

// Prefixe des caches du moteur : preserve tel quel, et jamais purge.
const CACHE_MOTEUR = 'tts-model-';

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
      const names = await caches.keys();
      const aSupprimer = names.filter(
        (name) => name !== APP_CACHE && !name.startsWith(CACHE_MOTEUR)
      );
      await Promise.all(aSupprimer.map((name) => caches.delete(name)));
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
  // Le modele et la voix sont sur Hugging Face : le worker du moteur s'en
  // occupe, on ne les intercepte pas.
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

  // Autres ressources (icones, wasm) : cache d'abord, puis mise a jour en
  // arriere-plan : la page reste rapide et se met a jour au passage.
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
