# Conselor

Conseil live de No-Limit Hold'em. Un dossier, un lancement silencieux, un arrêt.

PMU et PokerStars passent par le même pipeline. Le lecteur change au début (Qt pour PMU, Cocos pour PokerStars). La room choisit ensuite sa base. Le format de la table choisit le skill : `nlhe-cashgame-6max`, `nlhe-mtt` ou `nlhe-jackpot-sng`. Conselor calcule la fiche (profondeur, tapis effectif, SPR, prix du call, main, actions légales). Le modèle applique le skill et renvoie l'action, la taille et la raison. Il ne recalcule pas ces chiffres.

## Sur le PC Windows

Ce dépôt n'est pas le bureau. Une fois le dossier copié sur le PC :

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File ".\Poser sur le bureau.ps1"
```

Le script crée `Bureau\Conselor` et deux raccourcis sur le bureau :

- `Conselor` lance sans fenêtre. Un second clic ne fait rien.
- `Fermer Conselor` pose `logs\STOP` et arrête Conselor. Les clients poker restent ouverts.

Les deux clients peuvent être ouverts en même temps : un processus par room, chacun sur sa base.

Ce script de copie crée les raccourcis du bureau ; ce n'est pas un installateur Windows et il ne fournit pas de désinstalleur. Il ignore les environnements Python locaux, journaux, caches, bases SQLite et sauvegardes pour ne pas recopier des données privées.

Codex doit être installé. C'est le moteur de conseil par défaut (`solvia.json`, backend `codex`) : Luna (`gpt-6-luna`) conseille toutes les décisions préflop ; Sol (`gpt-6.1-sol`) conseille le postflop. Si l'app-server refuse le modèle postflop comme indisponible, Conselor réutilise Luna pour garder un avis et marque `routed=primary-fallback`, `requested_model` et `fallback_model` dans le journal. Cursor reste sélectionnable avec `--backend cursor` ou `SOLVIA_BACKEND=cursor`.

## Bases

| Room | Cash | MTT | Jackpot | Notes |
| --- | --- | --- | --- | --- |
| PMU | `data/pmu/hud_cash.sqlite3` | `data/pmu/hud_mtt.sqlite3` | `data/pmu/hud_jackpot.sqlite3` | `data/pmu/notes.sqlite3` |
| PokerStars | `data/pokerstars/hud_cash.sqlite3` | `data/pokerstars/hud_mtt.sqlite3` | `data/pokerstars/hud_jackpot.sqlite3` | `data/pokerstars/notes.sqlite3` |

Les fichiers vides sont créés au lancement. Les stats PMU déjà présentes sur le PC se recopient dans `data/pmu` (ou `SOLVIA_HUD_DB` pointe vers le fichier existant). PokerStars se remplit avec les historiques texte :

```powershell
python -m solvia.stars_hand_history
```

Le dossier cherché est `SOLVIA_STARS_HISTORY`, sinon le HandHistory local de PokerStars. Aucun joueur n'est inventé.

Les grilles préflop 20 à 200 BB sont dans `data/solver/preflop6`. Un pot limpé n'a pas de grille dans ce dossier. `SOLVIA_SOLVER_DATA` peut pointer vers le dossier du PC s'il est plus récent.

## Lancer à la main

Python 3.11 ou plus récent.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe conselor.py suivre CAPTURE.decisions.jsonl --suivre
```

Sous Linux : `.venv/bin/python -m pip install -r requirements.txt`.

`Lancer Conselor.vbs` et `Fermer Conselor.vbs` sont dans le dossier. Ils appellent `lancer_conselor.ps1` et `arreter_solvia.ps1` sans fenêtre. L'arrêt ne tue ni `pokerclient.exe` ni `PokerStars.exe`.

## Distribution Windows

Le projet n'a pas encore de binaire autonome ni d'installateur avec désinstallation. Le lancement dépend de Python 3.11 ou plus récent, de Frida, d'un client poker local et d'un moteur externe installé et authentifié (Codex par défaut, Cursor en option). Une Release ne doit donc pas être présentée comme autonome avant qu'un parcours d'installation et de désinstallation soit défini et testé sur une machine Windows propre.

Ne pas inclure les bases HUD/notes SQLite, leurs fichiers WAL/SHM ou sauvegardes, les historiques de mains, captures, journaux, `.venv`, fichiers `.env`, ni états locaux d'authentification. Le `solvia.json` fourni contient les valeurs applicatives par défaut ; toute configuration personnalisée doit être vérifiée avant distribution. Les grilles JSON sous `data/solver` sont des données applicatives distinctes. Avant une Release GitHub, fixer une version et une licence, préparer des notes de version, valider le paquet filtré et ses sommes de contrôle, puis vérifier l'installation, le lancement, la mise à niveau et la désinstallation sur un poste propre. Aucune Release n'est générée ou publiée par le dépôt pour le moment.


## Bases de plus de 100 Mo

Quatre bases dépassent la limite de 100 Mo de GitHub. Elles sont donc envoyées en paquets, dans `data_parts/`, et non dans leur emplacement d'origine.

Pour les reconstituer :

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\reassemble_db.ps1
```

```text
py -3.11 .\reassemble_db.py
```

Les scripts vérifient le SHA256. Le script Python exécute aussi `PRAGMA quick_check`. Détails dans `data_parts/README.md`.
