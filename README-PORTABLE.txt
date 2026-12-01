CHUCHOTEUR NUMERIQUE - utilisation portable
===========================================

Windows 10 / 11 64 bits. Aucune installation, aucun Python, aucune connexion.

1. Double-cliquer sur Chuchoteur.exe.
   Au premier lancement, Windows peut afficher un avertissement SmartScreen
   (executable non signe) : "Informations complementaires" puis "Executer quand meme".
2. L'interface s'ouvre et une icone apparait dans la zone de notification.
3. Selectionner du texte dans n'importe quelle application, puis appuyer sur
   Ctrl + Alt + F9. Re-appuyer pendant la lecture pour arreter.
4. Fermer la fenetre la masque ; clic droit sur l'icone pour la rouvrir ou quitter.

Reglages : settings.json (raccourci, mode science, journalisation du texte).
Journaux  : logs\chuchoteur.log et logs\formules_refusees.log.
Mode science : menu de l'icone ou reglages rapides ; suppose que AB2 = AB au carre.

Ne pas deplacer les fichiers separement : le dossier doit rester complet.
Si le dossier est en lecture seule, les reglages et journaux vont dans
%LOCALAPPDATA%\Chuchoteur.

Moteur : Kyutai Pocket TTS (poids CC-BY 4.0, (c) Kyutai). Voir NOTICE.txt.
Taille du dossier : environ 280 Mo.
