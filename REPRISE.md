# Reprise des travaux — Chuchoteur 0.5.1 (1er décembre 2026)

Point de départ après la phase de bêta. Ce document décrit l'état du dossier au
moment de la reprise, ce qui a été remis en état, et ce qui reste ouvert.

## Contexte

- Projet : lecture à voix haute de la sélection, 100 % locale (Pocket TTS Kyutai, CPU).
- Version : 0.5.1, POC fonctionnel (novembre 2026).
- Dossier déplacé de `P:\U_Read_It_2_Me` vers `P:\All-Inclusive APPS\U_Read_It_2_Me`.
- Les tests de la bêta ont suscité de l'intérêt et une demande qui devrait faire
  évoluer **le format** (conditionnement, diffusion) sans changer **la forme**
  (interface, usage). Décision à prendre avant de retoucher l'empaquetage.

## Ce qui a été vérifié le 1er décembre

| Contrôle | Résultat |
|---|---|
| Chemins de l'application | résolus depuis l'emplacement du paquet, aucune dépendance à l'ancien chemin |
| Démarrage du moteur | 2,1 s |
| Synthèse | 2,20 s d'audio en 0,43 s, soit **5,1× le temps réel** (quantifié) |
| Imports (`audio`, `hotkey`, `selection`, `ui`, `wininput`) | OK |
| Sortie audio | détectée (Razer BlackShark, 44 100 Hz) |
| Lecture audio réelle | 216 960 octets PCM (4,52 s) lus sans erreur, durée mesurée conforme |
| Normalisation française | OK (dates, ordinaux, pourcentages, formules) |

Commande de contrôle : `.venv\Scripts\python.exe scripts\smoke_test.py`

## Corrections apportées

1. **Dépôt git créé** avec un premier commit `c94712b` figéant l'état « 0.5.1 après
   bêta » (86 fichiers, 0,5 Mo ; binaires, modèle, `dist/`, `build/` et archives
   exclus par `.gitignore`).
2. **Chemins absolus supprimés** : les 33 scripts de `scripts/` et
   `models/french/config.yaml` utilisaient `P:\U_Read_It_2_Me`, devenu invalide.
   Ils dérivent maintenant la racine du projet de leur propre emplacement
   (`Path(__file__).resolve().parents[1]`).
3. **Générateurs de configuration** (`make_portable_config.py`, `make_rel_config.py`)
   réécrits : ils partent de `config.yaml`, désormais relatif, et produisent
   `config.portable.yaml` / `config.rel.yaml`.
4. **Scripts d'activation du venv** repointés vers le nouveau dossier (le
   `python.exe` du venv fonctionnait déjà : son préfixe vient de `pyvenv.cfg`).
5. **Manifeste de dépendances ajouté** : `requirements.txt` (exécution) et
   `requirements-dev.txt` (PyInstaller, UI Automation), épinglés sur les versions
   réellement installées.
6. **Contrôle d'installation** ajouté : `scripts/smoke_test.py` (démarre le moteur,
   synthétise, vérifie les chemins, l'audio, les imports ; aucun son, aucune fenêtre).
7. **Venv réparé** : `pyinstaller`, `cffi` et `comtypes` réinstallés pour régénérer
   les lanceurs `.exe` qui pointaient vers l'ancien dossier. `pyinstaller.exe
   --version` répond 6.22.3. (Seul effet de bord : `packaging` passe de 26.3 à 26.4,
   manifeste mis à jour.)
8. **Test audio réel** ajouté : `scripts/audio_test.py` (même chemin de code que
   l'application, `Player` + flux du moteur, sans interface).

## Points d'attention

- Les lanceurs `.exe` du venv ont été régénérés le 1/12 : `pyinstaller.exe` et
  `pyi-*.exe` fonctionnent à nouveau. `python -m PyInstaller` reste la forme la
  plus sûre en cas de nouveau déplacement (à refaire alors pour les lanceurs).
- L'état git ne contient pas le modèle (216 Mo), le moteur (22 Mo), `dist/` ni
  l'archive de diffusion : ce sont des artefacts, à sauvegarder séparément.
- Trois copies de l'application coexistent : la source, `dist\Chuchoteur`, et
  `P:\All-Inclusive APPS\Chuchoteur` (copie portable utilisée pendant la bêta).
  Le nettoyage est reporté : la demande de format peut changer le conditionnement.
- Le raccourci `Ctrl+Alt+F9` n'a toujours pas été validé physiquement depuis la
  reprise (à faire sur cette machine, puis sur un poste type collège).
- `tmp\` et `@AutomationLog.txt` sont des restes d'expérimentation (profil Edge,
  UI Automation), supprimables quand le format sera tranché.

## Comment travailler

```bat
:: environnement (déjà présent)
.venv\Scripts\python.exe --version        :: Python 3.12.0

:: contrôle de santé complet
.venv\Scripts\python.exe scripts\smoke_test.py

:: test audio réel (parle dans les haut-parleurs)
.venv\Scripts\python.exe scripts\audio_test.py

:: tests de normalisation (sans interface)
.venv\Scripts\python.exe scripts\test_abbrev.py
.venv\Scripts\python.exe scripts\test_normalize_cases.py
.venv\Scripts\python.exe scripts\test_science_mode.py

:: application complète (ouvre la fenêtre et parle)
start_chuchoteur.bat

:: reconstruction de l'exécutable (les lanceurs .exe du venv sont cassés)
.venv\Scripts\python.exe -m PyInstaller --noconfirm Chuchoteur.spec
```

Après `PyInstaller`, recopier `Assets\`, `models\`, `tools\`, `NOTICE.txt`,
`README-PORTABLE.txt` et `settings.json` à côté de `dist\Chuchoteur\Chuchoteur.exe`
(c'est la disposition de la copie portable de la bêta). L'automatisation de cette
recopie sera faite quand le format de diffusion sera arrêté.

## Réorientation vers une PWA (1er décembre 2026)

La bêta a retenu le principe d'une application web installable (PWA) à la place
de l'exécutable, pour simplifier le déploiement et couvrir Windows **et** les
tablettes Android distribuées par les départements.

**Décisions actées**

| Sujet | Décision |
|---|---|
| Cibles | Windows (Edge/Chrome) et tablettes Android ; Apple optionnel |
| Moteur | même Pocket TTS, en GGUF Q8 français (134 Mo) via WebAssembly, voix estelle |
| Capture Windows | presse-papier (`Ctrl+C`) puis clic sur une bulle toujours au premier plan |
| Capture Android | barre de sélection de texte (`ACTION_PROCESS_TEXT`), via un APK mince déployé par MDM — pas d'inventaire de partage |
| Hébergement phase 1 | application sur GitHub Pages, modèle sur Hugging Face |
| Hors ligne | téléchargement unique, stockage persistant, service worker |

**Contraintes techniques constatées**

- GitHub Pages ne peut pas héberger le modèle : limite de 100 Mo par fichier et
  plafond de 100 Go de bande passante par mois (soit ~750 premières installations
  de 134 Mo) — d'où le modèle sur Hugging Face en phase 1.
- Une PWA ne peut ni capter un raccourci système, ni lire la sélection d'une autre
  application, ni afficher de bulle au-dessus des autres apps sur Android : la bulle
  n'existe que sur desktop (Document Picture-in-Picture), et Android passe par le
  menu de sélection natif.
- Le son doit continuer quand l'élève retourne dans Word ou son manuel : à valider
  côté Android (gel des onglets en arrière-plan).

**État du spike `pwa/`**

- coquille PWA (manifeste, service worker, stockage persistant, jauge de
  téléchargement, écran de contrôle) : écrite et servie par `pwa/dev-server.js` ;
- modèle factice de 134 Mo pour prouver l'absence de retéléchargement et le
  fonctionnement hors ligne ;
- moteur WebAssembly, bulle Windows et coquille Android : étapes suivantes.

**Mesures du 1er décembre (PWA, Chrome 158, ce poste)**

| Mesure | Valeur |
|---|---|
| Premier son (texte court, après pré-tampon) | ~1,1 s |
| Débit de génération établi | 1,07 – 1,11× le temps réel (médiane 1,09×) |
| Lecture d'un paragraphe de 300 caractères (18,6 s d'audio) | fluide, sans coupure |
| Premier son sur texte long | ~2,5 s (le premier palier du modèle coûte plus cher) |
| Empreinte du cache | ~136 Mo (modèle 134 + voix 8 + moteur 2) |
| Persistance du stockage | refusée par Chrome (profil récent) ; cache conservé quand même |

**Règles produit**

- **300 caractères maximum** par lecture : environ trois phrases. L'outil
  accompagne une lecture, il ne la remplace pas (et il ne doit pas conduire
  l'adulte à déléguer l'aide à l'application).
- Le pré-tampon est adaptatif (1 s à 1,09×) : la latence augmente pour garantir
  un son continu, jamais l'inverse.
- La normalisation française (maths, dates, formules refusées) est le cœur de
  valeur : à porter en TypeScript juste après la stabilisation.

## Prochaines étapes

1. Faire passer le spike : installation, persistance, absence de retéléchargement,
   mode hors ligne (protocole dans `pwa/README.md`).
2. Brancher Pocket TTS WebAssembly (GGUF français + voix estelle) et mesurer le
   premier son et le ratio de génération sur cette machine, puis sur une tablette.
3. Bulle Windows (Document Picture-in-Picture + lecture du presse-papier).
4. APK Android mince : `ACTION_PROCESS_TEXT`, audio en arrière-plan, déploiement MDM.
5. Porter `normalize_fr.py` en TypeScript, avec les scripts de test Python comme oracle.
6. Garder l'exe 0.5.1 comme filet pour les sites bêta pendant la transition.
