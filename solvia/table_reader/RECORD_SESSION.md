# Enregistrer une session Qt

L’enregistreur conserve les messages bruts de scène et d’historique d’actions natif pour une relecture hors ligne. Il n’affiche aucun conseil.

## Démarrer et arrêter

Double-cliquez sur `record_session.bat`, ou lancez `python record_session.py` depuis ce dossier. Arrêtez avec `Ctrl+C` ou en fermant la fenêtre. L’arrêt se fait aussi lorsque le client se détache. Le programme affiche toutes les 10 secondes le nombre de snapshots et le nombre de scènes où le héros est à jouer.

Les captures sont écrites dans `captures/session-YYYYMMDD-HHMMSS.jsonl`. Chaque ligne contient l’heure de réception et le payload brut d’un snapshot ou d’un message `native_action_*`. Le fichier est vidé sur disque après chaque ligne. La limite est de 500 Mo par capture ; elle arrête proprement l’enregistrement lorsqu’elle est atteinte.

L’import du module ne démarre aucune attache. L’attachement en lecture seule démarre seulement lors de l’exécution du script.

## Avant de lancer

- Un seul client PMU ouvert (`pokerclient.exe`) ; sinon l'enregistreur refuse de démarrer (« sélection ambiguë »).
- Ne pas lancer le HUD (`live_hud.py`) en même temps : un seul lecteur Qt à la fois.
- Ouvrir la ou les tables, puis lancer l'enregistreur. Jouer normalement : rien n'est affiché sur la table.
- Une session de 30 à 60 minutes suffit pour une première validation. Le fichier se trouve ensuite dans `captures\`.
