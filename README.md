# Chuchoteur

Lire à voix haute le texte sélectionné, sur un raccourci clavier, **100 % en local**.

Projet pensé pour des élèves à besoins éducatifs particuliers (dys, etc.) sur les machines
de collège : pas de serveur, pas de réseau, pas de compte, pas de télémétrie.

> **Version PWA en cours de développement** — c'est le format retenu pour la suite
> (Windows et tablettes Android, sans installation ni droits administrateur).
> Elle vit dans [`pwa/`](pwa/README.md) et se teste ici :
> <https://all-inclusives.github.io/Chuchoteur/pwa/>
>
> Le POC Python décrit ci-dessous (0.5.1, exécutable Windows) reste la référence
> fonctionnelle et le filet des sites pilotes. État des lieux et décisions :
> [`REPRISE.md`](REPRISE.md).

## État : POC fonctionnel (novembre 2026)

| Brique | Choix | Pourquoi |
|---|---|---|
| Synthèse | **Kyutai Pocket TTS** (100 M paramètres, CPU) | tourne sans GPU, français, streaming, ~200 ms avant le premier son |
| Coquille | Python + pystray | icône de notification, raccourci global, capture de sélection |
| Capture | UI Automation, puis presse-papier (Ctrl+C) | fonctionne dans Word, navigateurs, PDF… |
| Audio | sounddevice (MME/WASAPI) | sortie directe, flux PCM au fil de l'eau |

## Démarrage

1. Double-cliquer sur **`start_chuchoteur.vbs`** (sans console) ou `start_chuchoteur.bat` (avec console de diagnostic).
2. Sélectionner du texte dans n'importe quelle application.
3. Appuyer sur **`Ctrl + Alt + F9`**.
4. Ré-appuyer pendant la lecture pour **arrêter**.

L'icône dans la zone de notification donne aussi : *Tester la voix*, *Ouvrir le journal*, *Quitter*.

> Le raccourci `Ctrl+Alt+R` était déjà pris sur la machine de développement ;
> `Ctrl+Alt+F9` est le défaut. Modifiable dans `settings.json`.

## Interface

Une fenêtre compacte (Tkinter, sans dépendance), pensée pour les écrans 15 pouces, avec la charte
orange `#ED7203` : sidebar blanche, cartes blanches, fond clair, toggles anti-aliasés.

- **Vue d'ensemble** : état, commandes, réglages rapides.
- **Dernière lecture** : texte sélectionné, texte envoyé au moteur, messages annexes.
- **Formules refusées** : journal des refus, avec raison et extrait exact.
- **Journal** : dernières lignes de `chuchoteur.log`.
- Fermeture = masquage dans la zone de notification ; « Ouvrir l'interface » la fait réapparaître.

Captures : `samples/ui_overview.png`, `samples/ui_reading.png`, `samples/ui_refusals.png`.

## Icône

L'icône vient de `Assets/chuchoteur-numerique-icone.svg`. Le SVG utilise des variables CSS
(`:root`), que la plupart des rasteriseurs ne gèrent pas : `scripts/render_icon.py` résout les
couleurs dans une copie (`*.rendered.svg`) puis rasterise en 512 px via `resvg`.
`scripts/make_ico.py` génère ensuite les PNG (16 → 256) et l'ICO multi-tailles
`Assets/chuchoteur-numerique.ico`, utilisé pour la fenêtre, la barre de titre, la sidebar et la
zone de notification.

## Configuration (`settings.json`)

```json
{
  "hotkey": "ctrl+alt+f9",
  "port": 8766,
  "quantize": true,
  "buffer_ms": 250,
  "use_uia": false
}
```

- `hotkey` : combinaison `ctrl`, `alt`, `shift`, `win` + une touche (`a`–`z`, `f1`–`f24`, `space`…).
- `quantize` : quantification int8 du modèle — **231 Mo de RAM au lieu de ~700 Mo**, et plus rapide.
- `buffer_ms` : pré-tampon audio avant lecture (250 ms = bon compromis latence/robustesse).
- `use_uia` : capture par UI Automation au lieu du presse-papier. Désactivé par défaut : UIA se bloque
  sur Chrome/Electron et exige COM dans chaque fil. Le presse-papier (Ctrl+C + restauration) est plus fiable.
- `science_mode` : valeur permanente (dans `settings.json`). Le menu de l'icône propose un **toggle de
  session**, non persistant, pour ne pas laisser une supposition active d'un élève à l'autre sur un poste
  partagé. Quand il est actif, un exposant perdu (`AB2`) est lu « AB au carré » au lieu d'être refusé.

## Développement

- Python 3.12 et venv local ; dépendances épinglées dans `requirements.txt`
  (`requirements-dev.txt` ajoute PyInstaller et UI Automation).
- Contrôle de santé sans interface (chemins, moteur, synthèse, audio, imports) :
  `.venv\Scripts\python.exe scripts\smoke_test.py` ; test de lecture réelle :
  `.venv\Scripts\python.exe scripts\audio_test.py`.
- Reconstruction de l'exécutable : `.venv\Scripts\pyinstaller.exe --noconfirm Chuchoteur.spec`
  (ou `.venv\Scripts\python.exe -m PyInstaller`).
  Les ressources `Assets/`, `models/`, `tools/`, `NOTICE.txt`, `README-PORTABLE.txt`
  et `settings.json` sont ensuite recopiées à côté de l'exécutable.
- Les scripts de `scripts/` dérivent la racine du projet de leur propre emplacement :
  le dossier peut être déplacé sans rien casser.
- État de reprise, décisions en attente et points ouverts : `REPRISE.md`.

## Mesures (machine de développement)

Machine : Intel i9-10900K (20 threads), Windows, **sans utiliser le GPU**.

| Mesure | Valeur |
|---|---|
| Premier son après la requête | 0,15 – 0,20 s |
| Vitesse de génération | 3,1× à 4,8× le temps réel (quantifié) |
| RAM du moteur | 231 Mo (quantifié) / ~620–700 Mo (non quantifié) |
| Disque | binaire 21 Mo + modèle 219 Mo + voix 7,6 Mo ≈ **250 Mo** |
| Format audio | 24 kHz, mono, 16 bits |

À valider sur une vraie machine de collège (i3/i5, 4–8 Go) : la vitesse devrait rester
au-dessus du temps réel, mais c'est **le test à faire en priorité**.

## Arborescence

```
run.py                     point d'entrée
chuchoteur/                coquille (config, moteur, TTS, audio, sélection, raccourci, tray)
models/french/             modèle Pocket TTS français + tokenizer + voix estelle (hors ligne)
tools/pocket-tts/          binaire Pocket TTS Windows (aucun Python requis côté moteur)
settings.json              réglages utilisateur
start_chuchoteur.vbs       lancement sans console
start_chuchoteur.bat       lancement avec console
logs/                      journaux (chuchoteur.log, pocket-tts.log)
scripts/                   scripts de test et d'outillage
samples/                   échantillons audio générés
```

## Ce qui est 100 % local

- Le moteur démarre en `127.0.0.1` uniquement.
- `HF_HOME` est redirigé vers `empty-cache/` et le modèle est chargé par chemin local :
  aucune requête vers Hugging Face au runtime.
- Aucun texte d'élève ne quitte la machine.

## Limites connues (POC)

- **Python 3.12 requis** pour l'instant (le poste doit l'avoir). L'objectif suivant est un
  exécutable autonome (PyInstaller ou portage Rust) pour un vrai portatif.
- La capture par UI Automation ne marche pas partout ; le repli presse-papier couvre la
  majorité des cas mais **échoue dans les applications élevées (admin) et certains terminaux**.
- Pas encore de réglage de vitesse de lecture (utile pour les dys) ni de surlignage des mots.
- Le raccourci global n'a pas pu être testé par injection dans l'environnement de
  développement (le bureau était occupé) : **à valider physiquement**.

## Licence et attribution

- Poids Pocket TTS : **CC-BY 4.0** — © Kyutai. Attribution obligatoire en cas de diffusion.
- Voix : voir la licence de chaque voix dans [`kyutai/tts-voices`](https://huggingface.co/kyutai/tts-voices).
- Le code de cette coquille vous appartient.

## Prochaines étapes

1. Test physique du raccourci sur cette machine, puis sur une machine type collège.
2. Banc d'écoute (enseignants/élèves) contre le Narrateur de Windows.
3. Empaquetage autonome sans Python + signature de l'exécutable.
4. Réglage de vitesse, choix de voix, éventuellement pauses entre phrases.
5. Dossier de présentation DSI : absence d'admin, absence de réseau, licence, procédure de
   déploiement (GPO/Intune ou dossier portable).
