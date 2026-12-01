/* Serveur de developpement minimal pour tester la PWA en local.
 * Aucune dependance : node pwa/dev-server.js
 *
 * - sert la racine du depot (pour les icones et le modele factice) ;
 * - en-tetes COOP/COEP utiles au WebAssembly multi-thread ;
 * - pas de cache HTTP, pour voir immediatement les modifications.
 */
import http from 'node:http';
import { readFile, stat } from 'node:fs/promises';
import { extname, join, normalize, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const RACINE = fileURLToPath(new URL('..', import.meta.url));
const PORT = Number(process.env.PORT || 8787);

const TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.webmanifest': 'application/manifest+json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.ico': 'image/x-icon',
  '.wasm': 'application/wasm',
  '.gguf': 'application/octet-stream',
  '.bin': 'application/octet-stream',
};

function cheminSur(fichier) {
  const cible = normalize(join(RACINE, decodeURIComponent(fichier)));
  if (!cible.startsWith(RACINE.endsWith(sep) ? RACINE : RACINE + sep)) return null;
  return cible;
}

const serveur = http.createServer(async (requete, reponse) => {
  const url = new URL(requete.url, `http://${requete.headers.host}`);
  let fichier = url.pathname;

  // La PWA doit etre servie a une adresse qui se termine par « / », sinon les
  // chemins relatifs (./app.js, ./styles.css) se resolvent depuis la racine et
  // renvoient 404.
  if (fichier === '/' || fichier === '') {
    reponse.writeHead(302, { location: '/pwa/' }).end();
    return;
  }
  if (fichier.endsWith('/')) fichier += 'index.html';

  const cible = cheminSur(fichier);
  if (!cible) {
    reponse.writeHead(403).end('Chemin refuse');
    return;
  }

  try {
    const infos = await stat(cible);
    if (infos.isDirectory()) {
      reponse.writeHead(302, { location: `${url.pathname}/index.html` }).end();
      return;
    }
    const donnees = await readFile(cible);
    reponse.writeHead(200, {
      'content-type': TYPES[extname(cible).toLowerCase()] || 'application/octet-stream',
      'content-length': donnees.length,
      'cache-control': 'no-store',
      'cross-origin-opener-policy': 'same-origin',
      'cross-origin-embedder-policy': 'credentialless',
      'cross-origin-resource-policy': 'cross-origin',
    });
    reponse.end(donnees);
  } catch {
    reponse.writeHead(404, { 'content-type': 'text/plain; charset=utf-8' }).end(`Introuvable : ${fichier}`);
  }
});

serveur.listen(PORT, '127.0.0.1', () => {
  console.log(`Chuchoteur PWA — http://127.0.0.1:${PORT}/`);
  console.log('Racine servie :', RACINE);
});
