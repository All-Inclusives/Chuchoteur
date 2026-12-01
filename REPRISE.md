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

## Prochaines étapes

1. Recevoir la demande issue de la bêta et arrêter le format de diffusion
   (portable, installeur, GPO/Intune) — sans changer l'interface.
2. Valider physiquement le raccourci et la capture sur cette machine, puis sur un
   poste de collège.
3. Trancher le nettoyage des trois copies et l'automatisation du packaging.
4. Poursuivre les chantiers fonctionnels ouverts du README : réglage de la vitesse,
   choix de la voix, pauses entre phrases, surlignage des mots.
