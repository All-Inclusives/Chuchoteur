/* Chuchoteur — PWA, écran de contrôle et banc d'essai.
 *
 * Le moteur Pocket TTS (WebAssembly, poids français + voix estelle) est chargé
 * en import dynamique : si les fichiers manquent, l'interface reste utilisable
 * et indique la commande à lancer.
 */

const BUILD = 'pwa-10';

// Regle produit : le Chuchoteur accompagne une lecture, il ne remplace pas la
// lecture. 300 caracteres environ trois phrases, et cela borne aussi la duree de
// synthese (~18 s d'audio) comme la tentation de faire lire des pages entieres.
const LIMITE = 300;

const $ = (id) => document.getElementById(id);

function humain(octets) {
  if (!octets) return '0 o';
  const unites = ['o', 'Ko', 'Mo', 'Go'];
  const i = Math.min(unites.length - 1, Math.floor(Math.log(octets) / Math.log(1024)));
  return `${(octets / 1024 ** i).toFixed(i === 0 ? 0 : 1)} ${unites[i]}`;
}

/* ------------------------------------------------------------------ stockage */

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
  const detail = $('detail-persistance');
  if (!navigator.storage || !navigator.storage.persist) {
    detail.textContent = 'Ce navigateur ne propose pas le stockage persistant.';
    return;
  }
  $('btn-persister').disabled = true;
  let accorde = false;
  try {
    accorde = await navigator.storage.persist();
  } catch (erreur) {
    detail.textContent = `Refus technique : ${erreur.message || erreur}`;
    $('btn-persister').disabled = false;
    return;
  }
  await rafraichirStockage();
  detail.textContent = accorde
    ? 'Accordé : le navigateur ne supprimera pas le modèle, même sous pression disque.'
    : 'Refusé : Chrome/Edge n\'accordent la persistance qu\'aux applications installées '
      + 'ou très utilisées. Installe l\'application, utilise-la une fois, puis réessaie.';
}

async function vider() {
  const noms = await caches.keys();
  await Promise.all(noms.map((nom) => caches.delete(nom)));
  $('detail-stockage').textContent =
    `${noms.length} cache(s) supprimé(s). Rechargez la page : le modèle sera retéléchargé à la prochaine lecture.`;
  if (moteur) {
    moteur.arreter();
    moteur = null;
  }
  afficherMoteur('Non démarré', '', 'Caches vidés : le moteur devra recharger le modèle.');
  await rafraichirStockage();
}

function versionChrome() {
  const trouve = /Chrome\/(\d+)/.exec(navigator.userAgent);
  return trouve ? Number(trouve[1]) : 0;
}

function afficherDiagnostic() {
  const ua = navigator.userAgent;
  const chrome = /Chrome\/(\d+)/.exec(ua);
  const android = /Android (\d+)/.exec(ua);
  const editeur = ua.includes('Edg') ? 'Edge' : ua.includes('Chrome') ? 'Chrome' : 'navigateur';
  const version = chrome ? `${editeur} ${chrome[1]}` : editeur;
  const simd = chrome && Number(chrome[1]) >= 91 ? 'probable' : 'incertain (Chrome ancien)';
  const memoire = navigator.deviceMemory ? `${navigator.deviceMemory} Go` : 'inconnue';
  const isole = self.crossOriginIsolated ? 'oui' : 'non';
  const mobile = android ? ` — Android ${android[1]}` : '';
  $('diagnostic').textContent =
    `build ${BUILD} — ${version}${mobile} — ${navigator.hardwareConcurrency} cœurs — ` +
    `${memoire} de RAM — SIMD : ${simd} — isolation inter-origines : ${isole}`;
}

/* -------------------------------------------------------------------- moteur */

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
    // ?v=BUILD : garantit que le moteur n'est jamais servi depuis une version
    // precedente du cache, meme si le service worker prend du retard.
    module = await import(`./engine/chuchoteur.js?v=${BUILD}`);
  } catch (erreur) {
    throw new Error(
      'Moteur non installé : lancez « pwa\\fetch-engine.cmd » puis rechargez la page. ' +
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
  $('btn-moteur').disabled = true;
  afficherMoteur('Chargement du moteur…', '');
  try {
    if (!moteur) moteur = await creerMoteur();
    await moteur.demarrer();
    $('jauge-moteur').hidden = true;
    afficherMoteur('Moteur prêt', 'ok', 'Voix estelle, modèle français en cache local.');
  } catch (erreur) {
    afficherMoteur('Moteur indisponible', 'ko', String(erreur.message || erreur));
  } finally {
    $('btn-moteur').disabled = false;
  }
}

function majCompteur() {
  const champ = $('texte');
  const compteur = $('compteur');
  const nombre = champ.value.length;
  compteur.textContent = `${nombre} / ${LIMITE} caractères`;
  compteur.className = nombre >= LIMITE ? 'detail limite' : 'detail';
}

function resume(mesures) {
  if (!mesures) return '';
  const alerte = mesures.retards > 0 ? ` ⚠ ${mesures.retards} retard(s) de lecture` : '';
  return (
    `premier son ${mesures.premier_son_audio_ms} ms — ` +
    `${mesures.audio_s} s d'audio en ${mesures.generation_ms} ms ` +
    `(${mesures.rtf}× le temps réel), pré-tampon ${mesures.prebuffer_ms} ms, ` +
    `${mesures.tampons} tampons${alerte}`
  );
}

async function tenterPersistance() {
  if (!navigator.storage || !navigator.storage.persist) return;
  if (await navigator.storage.persisted()) return;
  // Chrome accorde plus facilement la persistance apres un usage reel.
  const accorde = await navigator.storage.persist();
  if (accorde) {
    $('detail-persistance').textContent =
      'Accordé après usage : le navigateur conservera le modèle.';
    await rafraichirStockage();
  }
}

async function lire() {
  const etat = $('etat-lecture');
  const champ = $('texte');
  let texte = champ.value.trim();
  if (!texte) {
    etat.textContent = 'Aucun texte à lire.';
    etat.className = 'etat ko';
    return;
  }
  if (texte.length > LIMITE) {
    texte = texte.slice(0, LIMITE);
    champ.value = texte;
    etat.textContent = `Texte ramené à ${LIMITE} caractères : le Chuchoteur lit un extrait, pas une page.`;
    etat.className = 'etat';
  }
  majCompteur();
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
      $('mesures').textContent = resume(mesures);
      if (mesures.rtf < 0.5) {
        etat.textContent =
          `Appareil trop lent pour ce moteur (${mesures.rtf}× le temps réel) : ` +
          'la lecture serait saccadée. Un moteur plus léger est à l\'étude.';
        etat.className = 'etat ko';
      } else {
        etat.textContent = 'Lecture terminée.';
        etat.className = 'etat ok';
      }
      await tenterPersistance();
    }
  } catch (erreur) {
    etat.textContent = `Lecture impossible : ${erreur.message || erreur}`;
    etat.className = 'etat ko';
  } finally {
    $('btn-lire').disabled = false;
  }
}

async function banc() {
  const etat = $('etat-lecture');
  const texte = 'Le théorème de Pythagore : dans un triangle rectangle, a² + b² = c².';
  $('btn-banc').disabled = true;
  try {
    if (!moteur) moteur = await creerMoteur();
    if (!moteur.pret) await moteur.demarrer();
    const resultats = [];
    for (let i = 0; i < 3; i += 1) {
      etat.textContent = `Lecture ${i + 1} sur 3…`;
      const mesures = await moteur.lire(texte);
      if (mesures) resultats.push(mesures);
    }
    const rtfs = resultats.map((m) => m.rtf).sort((a, b) => a - b);
    const sons = resultats.map((m) => m.premier_son_audio_ms).sort((a, b) => a - b);
    const retards = resultats.reduce((total, m) => total + m.retards, 0);
    etat.textContent =
      `Banc d'essai — médiane ${rtfs[1]}× le temps réel ` +
      `(min ${rtfs[0]}×, max ${rtfs[2]}×), premier son médian ${sons[1]} ms` +
      (retards ? `, ${retards} retard(s) cumulés.` : ', aucune coupure.');
    etat.className = retards ? 'etat' : 'etat ok';
  } catch (erreur) {
    etat.textContent = `Banc d'essai impossible : ${erreur.message || erreur}`;
    etat.className = 'etat ko';
  } finally {
    $('btn-banc').disabled = false;
  }
}

/* ------------------------------------------------------------------ démarrage */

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

  // Navigateur anterieur au SIMD WebAssembly (Chrome 91) : le moteur serait
  // vingt fois trop lent. Autant le dire avant de telecharger 134 Mo.
  if (versionChrome() && versionChrome() < 91) {
    $('detail-moteur').textContent =
      `Navigateur ancien (Chrome ${versionChrome()}) : sans SIMD WebAssembly, la synthèse ` +
      'sera très lente. Mettre à jour le navigateur avant de charger le moteur.';
    $('detail-moteur').className = 'detail limite';
  }

  $('btn-moteur').addEventListener('click', preparerMoteur);
  $('btn-banc').addEventListener('click', banc);
  $('btn-persister').addEventListener('click', persister);
  $('btn-vider').addEventListener('click', vider);
  $('btn-lire').addEventListener('click', lire);

  $('texte').maxLength = LIMITE;
  $('texte').addEventListener('input', majCompteur);
  majCompteur();

  afficherDiagnostic();
  await rafraichirStockage();
}

demarrer();
