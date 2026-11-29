# Bases volumineuses, decoupees en paquets

Ces dossiers contiennent les bases de plus de 100 Mo, que GitHub refuse en un seul fichier. Chaque base a ete photographiee (copie SQLite coherente), compressee en zip, puis decoupee en paquets de 45 Mo ou moins.

Pour les reconstituer a la racine du depot :

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\reassemble_db.ps1
```

```text
py -3.11 .\reassemble_db.py
```

Les scripts verifient le SHA256 de chaque paquet, de l'archive et de la base. Le script Python execute aussi `PRAGMA quick_check`. Pour ecrire ailleurs que dans le depot, passer `-Dest` (PowerShell) ou `--dest` (Python). Le manifeste est `MANIFEST.json`.
