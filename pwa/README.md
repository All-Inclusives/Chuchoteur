# Chuchoteur — spike PWA

Application publiée : <https://all-inclusives.github.io/Chuchoteur/pwa/>
(la racine du site redirige vers `/pwa/`).

## Publication

Le site est servi par **GitHub Pages** depuis la branche `main`, dossier `/ (root)`
du dépôt <https://github.com/All-Inclusives/Chuchoteur>. Conséquences :

- l'application vit sous un **sous-chemin** (`/Chuchoteur/pwa/`) : tous les chemins
  du code sont relatifs, c'est ce qui la rend indépendante de l'hébergement ;
- les fichiers du moteur (`pwa/pkg`, `pwa/engine/worker.js`, `tts-client.js`,
  2,5 Mo) sont **versionnés**, sinon le site publié n'aurait pas de moteur ;
- le modèle (134 Mo) et la voix restent sur **Hugging Face** : GitHub Pages est
  plafonné à 100 Mo par fichier et 100 Go de bande passante par mois ;
- `.nojekyll` évite tout traitement Jekyll, et `index.html` à la racine redirige
  vers l'application.

Après un `git push` sur `main`, la publication prend une à deux minutes. En cas de
doute sur la version servie, le sous-titre de l'application affiche le numéro de
build (`build pwa-9`).

## Lancer en local

But du spike : vérifier, avant d'écrire le moteur, que le modèle se télécharge
**une seule fois**, reste **persistant**, et que l'application fonctionne
**hors ligne**. Le fichier de modèle utilisé ici est un **factice de 134 Mo**
(la taille exacte du GGUF français) pour valider les 134 Mo réels de bout en bout
sans dépendre du réseau.

## Lancer

```bat
node pwa\dev-server.js
```

Puis ouvrir <http://127.0.0.1:8787/> (redirige vers `/pwa/`) dans Edge ou Chrome 158.
L'application **doit** être servie depuis une adresse terminée par `/` : sinon les
chemins relatifs `./app.js` et `./styles.css` se résolvent depuis la racine et
tombent en 404 (page sans style, boutons inactifs). Après une correction, recharger
avec `Ctrl+F5` pour contourner le cache HTTP.

## Protocole de vérification

1. **Installation** — le badge « Installable » apparaît à droite de l'en-tête ;
   cliquer dessus (ou icône d'installation dans la barre d'adresse) et installer.
   L'application s'ouvre alors dans sa propre fenêtre.
2. **Persistance** — cliquer « Rendre le stockage persistant ». En cas de refus,
   c'est un signal à traiter : Chromium refuse parfois en mode « navigation privée »
   ou si le quota est déjà saturé.
3. **Téléchargement** — cliquer « Télécharger le modèle », suivre la jauge jusqu'à 100 %
   et vérifier « Modèle disponible hors ligne » avec 128 Mo (134 356 064 octets).
4. **Pas de retéléchargement** — fermer la fenêtre, la rouvrir : le statut doit être
   immédiatement « Modèle disponible hors ligne », sans jauge ni réseau.
   Vérifier dans l'onglet Réseau du DevTools qu'aucune requête vers `spike-model.bin`
   n'est émise.
5. **Hors ligne** — DevTools → Application → Service Workers → cocher « Offline »,
   puis recharger : l'interface s'affiche, le modèle reste disponible, le bouton
   « Vérifier le cache » répond.
6. **Robustesse** — « Vider le cache (test) » doit faire repasser l'application en
   « Modèle absent du cache », preuve que la détection est réelle et pas un décor.

## Brancher le moteur Pocket TTS

Le moteur navigateur vient de [tts-web](https://github.com/idle-intelligence/tts-web)
(MIT). Ses fichiers ne sont pas versionnés ici : un script les récupère (2 Mo).

```bat
pwa\fetch-engine.cmd
```

Le `.cmd` lance le `.ps1` avec `-ExecutionPolicy Bypass` — nécessaire car le script
n'est pas signé et les postes gérés bloquent les scripts non signés.

Le script prend les fichiers du **site déployé** (et non de la branche `gh-pages`,
dont le worker est une version anglaise sans paramètre de langue), affiche leur
empreinte SHA-256, et **échoue volontairement** si le worker téléchargé ne contient
pas `voiceBaseUrl` et `languages/` : cela signifierait que le build en ligne ne gère
pas les langues, et il faudrait alors reconstruire le moteur depuis `main`.

Recharger ensuite la page, puis « Charger le moteur » : les poids français
(134 Mo) et la voix estelle (8 Mo) sont téléchargés au premier usage et conservés
dans le stockage du navigateur. La carte « Moteur » affiche la progression, et la
carte « Essai » donne les mesures après lecture : premier son, durée générée,
ratio temps réel.

## Ce qui n'est pas encore là

- la bulle Windows (Document Picture-in-Picture) ;
- la coquille Android (`ACTION_PROCESS_TEXT`) et le partage système ;
- le service worker n'est actif qu'en HTTP local ou HTTPS : `file://` ne fonctionne pas.

## Détail du spike

Le modèle factice est servi à la racine (`/spike-model.bin`), donc **hors du scope**
du service worker (`/pwa/`) : c'est la page qui le télécharge et le stocke
elle-même dans `Cache Storage`. En production, le modèle sera placé sous le scope
de l'application (`/pwa/model/…`) pour que le service worker le serve directement.
