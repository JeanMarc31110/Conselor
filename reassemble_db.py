"""Reassemble Conselor database parts, verify SHA256, and restore the original files."""
from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import sys
import zipfile
from pathlib import Path

PART_PREFIX_HELP = "Reads data_parts/MANIFEST.json and writes the original .sqlite3 files."


def sha256_file(path: Path, bufsize: int = 8 * 1024 * 1024) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(bufsize)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def find_repo_root(start: Path) -> Path:
    for candidate in (start, *start.parents):
        if (candidate / "data_parts" / "MANIFEST.json").is_file():
            return candidate
    raise SystemExit(f"MANIFEST.json introuvable a partir de {start}")


def join_parts(part_dir: Path, parts: list[dict], dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("wb") as out:
        for rec in parts:
            p = part_dir / rec["name"]
            if not p.is_file():
                raise SystemExit(f"paquet manquant: {p}")
            data = p.read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            if digest != rec["sha256"]:
                raise SystemExit(f"SHA256 incorrect pour {p}")
            if len(data) != rec["bytes"]:
                raise SystemExit(f"taille incorrecte pour {p}")
            out.write(data)


def quick_check(path: Path) -> str:
    conn = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=30)
    try:
        row = conn.execute("PRAGMA quick_check").fetchone()
        return row[0] if row else ""
    finally:
        conn.close()


def reassemble(repo_root: Path, dest_root: Path, run_quick_check: bool, force: bool = False) -> int:
    manifest_path = repo_root / "data_parts" / "MANIFEST.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    errors = 0
    for item in manifest["files"]:
        rel = item["original_path"]
        part_dir = repo_root / "data_parts" / Path(rel).parent
        archive_path = dest_root / ".reassemble_tmp" / item["archive_name"]
        print(f"=== {rel} ===")
        print(f"  assemblage de {len(item['parts'])} paquet(s)")
        join_parts(part_dir, item["parts"], archive_path)
        arch_hash = sha256_file(archive_path)
        if arch_hash != item["archive_sha256"]:
            print(f"  ERREUR SHA256 de l'archive")
            errors += 1
            continue
        print(f"  archive SHA256 ok")
        out_path = dest_root / rel
        out_path.parent.mkdir(parents=True, exist_ok=True)
        if out_path.exists() and not force:
            print(f"  ERREUR: {out_path} existe deja (passer --force pour ecraser)")
            errors += 1
            continue
        if out_path.exists():
            out_path.unlink()
        with zipfile.ZipFile(archive_path, "r") as zf:
            names = zf.namelist()
            expected = Path(rel).name
            if expected not in names:
                print(f"  ERREUR: {expected} absent de l'archive ({names})")
                errors += 1
                continue
            with zf.open(expected) as src, out_path.open("wb") as dst:
                while True:
                    chunk = src.read(8 * 1024 * 1024)
                    if not chunk:
                        break
                    dst.write(chunk)
        snap_hash = sha256_file(out_path)
        if snap_hash != item["snapshot_sha256"]:
            print(f"  ERREUR SHA256 de la base reassembled={snap_hash}")
            errors += 1
            continue
        print(f"  base SHA256 ok ({out_path.stat().st_size} octets)")
        if run_quick_check:
            check = quick_check(out_path)
            if check != "ok":
                print(f"  ERREUR PRAGMA quick_check={check!r}")
                errors += 1
                continue
            print(f"  PRAGMA quick_check ok")
    tmp = dest_root / ".reassemble_tmp"
    if tmp.exists():
        for p in tmp.glob("*"):
            p.unlink()
        tmp.rmdir()
    if errors:
        print(f"ECHEC: {errors} erreur(s)")
        return 1
    print("OK: toutes les bases ont ete reconstituees et verifiees.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Reconstitue les bases Conselor a partir des paquets data_parts."
    )
    parser.add_argument(
        "--repo",
        type=Path,
        default=None,
        help="Racine du depot (par defaut: dossier du script ou parent de data_parts).",
    )
    parser.add_argument(
        "--dest",
        type=Path,
        default=None,
        help="Dossier de destination (par defaut: la racine du depot).",
    )
    parser.add_argument(
        "--no-quick-check",
        action="store_true",
        help="Ne pas executer PRAGMA quick_check.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Ecraser une base deja presente a la destination.",
    )
    args = parser.parse_args()
    start = args.repo.resolve() if args.repo else Path(__file__).resolve().parent
    repo_root = find_repo_root(start)
    dest_root = args.dest.resolve() if args.dest else repo_root
    return reassemble(repo_root, dest_root, run_quick_check=not args.no_quick_check, force=args.force)


if __name__ == "__main__":
    raise SystemExit(main())
