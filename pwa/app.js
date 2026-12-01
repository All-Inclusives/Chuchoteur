/* Chuchoteur — spike PWA : stockage du modele et verification hors ligne.
 *
 * Le modele est telecharge une seule fois, stocke dans le cache du service
 * worker, et marque comme persistant pour ne pas etre evince. Rien de tout
 * cela ne depend du reseau une fois le telechargement termine.
 */

const MODEL_CACHE = 'chuchoteur-model-pocket-fr-q8-v1';

// A incrementer a chaque modification de l'application, en meme temps que
// APP_CACHE dans sw.js : affiche en sous-titre pour reperer une vieille version.
const BUILD = 'pwa-3';

// Spike : fichier factice de 134 Mo servi par le serveur de developpement.
// Etape suivante, on bascule sur le vrai GGUF :
//   https://huggingface.co/idle-intelligence/pocket-tts-gguf/resolve/main/languages/french/pocket-tts-q8_0.gguf
const MODEL_URL = new URL('../spike-model.bin', location.href);

const $ = (id) => document.getElementById(id);

function humain(octets) {
  if (!octets) return '0 o';
  const unites = ['o', 'Ko', 'Mo', 'Go'];
  const i = Math.min(unites.length - 1, Math.floor(Math.log(octets) / Math.log(1024)));
  return `${(octets / 1024 ** i).toFixed(i === 0 ? 0 : 1)} ${unites[i]}`;
}

async function cacheModele() {
  return caches.open(MODEL_CACHE);
}

async function modeleEnCache() {
  const cache = await cacheModele();
  const hit = await cache.match(MODEL_URL.href);
  if (!hit) return null;
  const blob = await hit.blob();
  return { taille: blob.size };
}

function afficherModele(etat, classe, detail) {
  const el = $('etat-modele');
  el.textContent = etat;
  el.className = `etat ${classe || ''}`;
  if (detail !== undefined) $('detail-modele').textContent = detail;
}

async function rafraichirModele() {
  const enCache = await modeleEnCache();
  if (enCache) {
    afficherModele('Modèle disponible hors ligne', 'ok',
      `${humain(enCache.taille)} en cache — aucun réseau nécessaire à l'ouverture.`);
    $('btn-telecharger').textContent = 'Retélécharger (test)';
  } else {
    afficherModele('Modèle absent du cache', 'ko',
      'Premier lancement : le téléchargement se fait une seule fois.');
    $('btn-telecharger').textContent = 'Télécharger le modèle';
  }
}

async function telecharger() {
  const bouton = $('btn-telecharger');
  bouton.disabled = true;
  $('jauge').hidden = false;
  afficherModele('Téléchargement en cours…', '', '');

  try {
    const url = new URL(MODEL_URL);
    url.searchParams.set('dl', '1'); // le service worker laisse passer : on gere le cache ici
    const reponse = await fetch(url, { cache: 'no-store' });
    if (!reponse.ok || !reponse.body) throw new Error(`HTTP ${reponse.status}`);

    const total = Number(reponse.headers.get('content-length')) || 0;
    const lecteur = reponse.body.getReader();
    const morceaux = [];
    let recu = 0;

    for (;;) {
      const { done, value } = await lecteur.read();
      if (done) break;
      morceaux.push(value);
      recu += value.length;
      if (total) {
        const pct = Math.min(100, (recu / total) * 100);
        $('jauge-remplissage').style.width = `${pct}%`;
        afficherModele('Téléchargement en cours…', '', `${pct.toFixed(0)} % — ${humain(recu)} / ${humain(total)}`);
      } else {
        afficherModele('Téléchargement en cours…', '', humain(recu));
      }
    }

    const blob = new Blob(morceaux, { type: 'application/octet-stream' });
    const cache = await cacheModele();
    await cache.put(MODEL_URL.href, new Response(blob, {
      headers: { 'content-type': 'application/octet-stream', 'content-length': String(blob.size) },
    }));

    $('jauge-remplissage').style.width = '100%';
    await rafraichirModele();
    await rafraichirStockage();
  } catch (erreur) {
    afficherModele('Échec du téléchargement', 'ko', String(erreur));
    $('jauge').hidden = true;
  } finally {
    bouton.disabled = false;
  }
}

async function rafraichirStockage() {
  const el = $('etat-stockage');
  if (!navigator.storage || !navigator.storage.estimate) {
    el.textContent = 'API de stockage indisponible dans ce navigateur';
    el.className = 'etat ko';
    return;
  }
  const { usage = 0, quota = 0 } = await navigator.storage.estimate();
  const persistant = await navigator.storage.persisted();
  $('detail-stockage').textContent =
    `${humain(usage)} utilisés sur ${humain(quota)} disponibles — ` +
    `stockage persistant : ${persistant ? 'oui' : 'non'}.`;
  el.textContent = persistant
    ? 'Le navigateur conservera le modèle'
    : 'Stockage non persistant : demander la persistance';
  el.className = `etat ${persistant ? 'ok' : 'ko'}`;
  $('btn-persister').disabled = persistant;
}

async function persister() {
  if (!navigator.storage || !navigator.storage.persist) return;
  const accorde = await navigator.storage.persist();
  $('etat-stockage').textContent = accorde
    ? 'Stockage persistant accordé'
    : 'Le navigateur a refusé — le cache peut être évincé';
  $('etat-stockage').className = `etat ${accorde ? 'ok' : 'ko'}`;
  await rafraichirStockage();
}

async function vider() {
  const noms = await caches.keys();
  await Promise.all(noms.map((nom) => caches.delete(nom)));
  $('detail-cache').textContent = `${noms.length} cache(s) supprimé(s) — rechargez la page.`;
  await rafraichirModele();
  await rafraichirStockage();
}

async function verifierCache() {
  const noms = await caches.keys();
  const enCache = await modeleEnCache();
  $('detail-cache').textContent = enCache
    ? `Modèle présent (${humain(enCache.taille)}). Caches : ${noms.join(', ')}.`
    : `Modèle absent. Caches : ${noms.join(', ') || 'aucun'}.`;
}

let moteur = null;

function afficherMoteur(texte, classe, detail) {
  const el = $('etat-moteur');
  el.textContent = texte;
  el.className = `etat ${classe || ''}`;
  if (detail !== undefined) $('detail-moteur').textContent = detail;
}

function afficherProgression({ loaded = 0, total = 0 } = {}) {
  const jauge = $('jauge-moteur');
  if (!total) return;
  jauge.hidden = false;
  const pct = Math.min(100, (loaded / total) * 100);
  $('jauge-moteur-remplissage').style.width = `${pct}%`;
  afficherMoteur('Téléchargement…', '', `${pct.toFixed(0)} % — ${humain(loaded)} / ${humain(total)}`);
}

async function creerMoteur() {
  let module;
  try {
    module = await import('./engine/chuchoteur.js');
  } catch (erreur) {
    throw new Error(
      'Moteur non installé : lancez « pwa\\fetch-engine.ps1 » puis rechargez la page. ' +
      String(erreur)
    );
  }
  return new module.Chuchoteur({
    onStatus: (texte, progression) => {
      afficherMoteur(texte, '');
      if (progression) afficherProgression(progression);
    },
    onError: (erreur) => afficherMoteur('Erreur moteur', 'ko', String(erreur)),
  });
}

async function preparerMoteur() {
  afficherMoteur('Chargement du moteur…', '');
  $('btn-moteur').disabled = true;
  try {
    if (!moteur) moteur = await creerMoteur();
    await moteur.demarrer();
    $('jauge-moteur').hidden = true;
    afficherMoteur('Moteur prêt', 'ok', 'Voix estelle, modèle français 134 Mo en cache local.');
  } catch (erreur) {
    afficherMoteur('Moteur indisponible', 'ko', String(erreur.message || erreur));
  } finally {
    $('btn-moteur').disabled = false;
  }
}

async function lire() {
  const etat = $('etat-lecture');
  const texte = $('texte').value.trim();
  if (!texte) {
    etat.textContent = 'Aucun texte à lire.';
    etat.className = 'etat ko';
    return;
  }
  if (moteur && moteur.enCours) {
    moteur.arreter();
    etat.textContent = 'Lecture arrêtée.';
    etat.className = 'etat';
    return;
  }

  $('btn-lire').disabled = true;
  try {
    if (!moteur) moteur = await creerMoteur();
    if (!moteur.pret) {
      etat.textContent = 'Préparation du moteur (premier lancement : téléchargement du modèle)…';
      etat.className = 'etat';
      await moteur.demarrer();
      $('jauge-moteur').hidden = true;
      afficherMoteur('Moteur prêt', 'ok');
    }
    etat.textContent = 'Synthèse en cours…';
    etat.className = 'etat';
    const mesures = await moteur.lire(texte);
    if (mesures) {
      $('mesures').textContent =
        `Premier son : ${mesures.premier_son_audio_ms} ms — ` +
        `${mesures.audio_s} s d'audio générées en ${mesures.generation_ms} ms ` +
        `(${mesures.rtf}× le temps réel), ${mesures.tampons} tampons.`;
      etat.textContent = 'Lecture terminée.';
      etat.className = 'etat ok';
    }
  } catch (erreur) {
    etat.textContent = `Lecture impossible : ${erreur.message || erreur}`;
    etat.className = 'etat ko';
  } finally {
    $('btn-lire').disabled = false;
  }
}

function suivreInstallation() {
  window.addEventListener('beforeinstallprompt', (event) => {
    event.preventDefault();
    const badge = $('badge-install');
    badge.hidden = false;
    badge.style.cursor = 'pointer';
    badge.addEventListener('click', () => event.prompt());
  });
  window.addEventListener('appinstalled', () => {
    $('badge-install').hidden = true;
  });
}

async function demarrer() {
  if ('serviceWorker' in navigator) {
    try {
      const enregistrement = await navigator.serviceWorker.register('./sw.js', { scope: './' });
      await navigator.serviceWorker.ready;
      if (enregistrement.waiting) enregistrement.waiting.postMessage({ type: 'SKIP_WAITING' });
    } catch (erreur) {
      console.error('Service worker indisponible', erreur);
    }
  }

  suivreInstallation();
  const sousTitre = document.querySelector('.sous-titre');
  if (sousTitre) sousTitre.textContent = `Spike PWA — build ${BUILD}`;
  $('btn-telecharger').addEventListener('click', telecharger);
  $('btn-verifier').addEventListener('click', verifierCache);
  $('btn-persister').addEventListener('click', persister);
  $('btn-vider').addEventListener('click', vider);
  $('btn-lire').addEventListener('click', lire);
  $('btn-moteur').addEventListener('click', preparerMoteur);

  await rafraichirModele();
  await rafraichirStockage();
  await verifierCache();
}

demarrer();
