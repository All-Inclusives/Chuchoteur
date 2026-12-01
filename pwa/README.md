# Chuchoteur — spike PWA

But du spike : vérifier, avant d'écrire le moteur, que le modèle se télécharge
**une seule fois**, reste **persistant**, et que l'application fonctionne
**hors ligne**. Le fichier de modèle utilisé ici est un **factice de 134 Mo**
(la taille exacte du GGUF français) pour valider les 134 Mo réels de bout en bout
sans dépendre du réseau.

## Lancer

```bat
node pwa\dev-server.js
```

Puis ouvrir <http://127.0.0.1:8787/> dans Edge ou Chrome 158.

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

## Ce qui n'est pas encore là

- le moteur Pocket TTS en WebAssembly (le bouton « Lire » ne produit pas de son) ;
- la bulle Windows (Document Picture-in-Picture) ;
- la coquille Android (`ACTION_PROCESS_TEXT`) et le partage système ;
- le service worker n'est actif qu'en HTTP local ou HTTPS : `file://` ne fonctionne pas.
