"""Offline backup and verification of a stopped Minecraft world directory."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys
import unicodedata
import zipfile

MANIFEST = "tlc-manifest.json"
BLOCK = 1024 * 1024
MAX_FILES = 50_000
MAX_BYTES = 8 * 1024**3
MAX_MANIFEST = 16 * BLOCK
EPOCH = (1980, 1, 1, 0, 0, 0)


def need(ok, explanation):
    if not ok:
        raise ValueError(explanation)


def safe_path(path):
    path = path.absolute()
    for part in reversed((path, *path.parents)):
        info = part.lstat() if part.exists() or part.is_symlink() else None
        if info:
            need(not stat.S_ISLNK(info.st_mode) and not
                 getattr(info, "st_file_attributes", 0) & 0x400, f"Liens interdits : {part}")
    return path


def file_name(name):
    need(isinstance(name, str) and len(name) <= 1024, "Nom de fichier invalide")
    parts = name.split("/")
    for p in parts:
        ok = (p not in {"", ".", ".."} and len(p) <= 255 and not p.endswith((" ", "."))
              and not any(c in '<>:"\\|?*' or ord(c) < 32 or ord(c) == 127 for c in p)
              and not re.fullmatch(r"CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³]", p.split(".")[0], re.I))
        need(ok, f"Chemin portable invalide : {name!r}")
    need(name.casefold() != MANIFEST, "Nom de fichier réservé")
    return parts


def validate_names(files):
    need(len(files) <= MAX_FILES, "Trop de fichiers")
    folded = {}
    seen = set()
    for item in files:
        name = item["path"]
        parts = file_name(name)
        need(name not in seen, "Fichier dupliqué")
        seen.add(name)
        for i in range(len(parts)):
            n = "/".join(parts[:i + 1])
            k = unicodedata.normalize("NFC", n).casefold()
            need(folded.setdefault(k, n) == n, "Collision de noms")
    for name in sorted(seen):
        need(not any(str(p) in seen for p in PurePosixPath(name).parents), "Conflit fichier/répertoire")


def measure(src, dst=None):
    size = 0
    digest = hashlib.sha256()
    while block := src.read(BLOCK):
        size += len(block)
        need(size <= MAX_BYTES, "Fichier trop volumineux")
        digest.update(block)
        if dst is not None:
            dst.write(block)
    return size, digest.hexdigest()


def entry(path):
    z = zipfile.ZipInfo(path, EPOCH)
    z.create_system = 3
    z.external_attr = (stat.S_IFREG | 0o600) << 16
    z.compress_type = zipfile.ZIP_DEFLATED
    return z


def raise_walk_error(error):
    raise error


def walk(source):
    for base, dirs, names in os.walk(source, followlinks=False, onerror=raise_walk_error):
        for directory in dirs:
            safe_path(Path(base) / directory)
        for name in names:
            path = safe_path(Path(base) / name)
            need(stat.S_ISREG(path.lstat().st_mode), f"Fichier non ordinaire : {path}")
            yield {"path": path.relative_to(source).as_posix(), "local": path}


def backup(source, archive):
    source, archive = safe_path(source), safe_path(archive)
    need(source.is_dir(), "Répertoire source absent")
    need(archive.parent.is_dir(), "Parent de l’archive absent")
    need(not archive.is_relative_to(source), "L’archive doit être hors du dossier source")
    files = sorted(walk(source), key=lambda f: f["path"])
    validate_names(files)
    need(0 < sum(f["local"].stat().st_size for f in files) <= MAX_BYTES, "Source vide ou trop volumineuse")
    manifest = []
    total = 0
    with archive.open("xb") as out, zipfile.ZipFile(out, "w") as z:
        for f in files:
            path = safe_path(f["local"])
            before = path.stat()
            with path.open("rb") as src, z.open(entry(f["path"]), "w", force_zip64=True) as dst:
                size, sha = measure(src, dst)
            after = path.stat()
            total += size
            need(total <= MAX_BYTES, "Source trop volumineuse")
            need((size, before.st_ino, before.st_mtime_ns) ==
                 (after.st_size, after.st_ino, after.st_mtime_ns) and size == before.st_size,
                 "Source modifiée pendant la copie")
            manifest.append(dict(path=f["path"], size=size, sha256=sha))
        payload = json.dumps({"format": 1, "files": manifest}, sort_keys=True, ensure_ascii=False).encode("utf-8")
        need(len(payload) <= MAX_MANIFEST, "Inventaire trop volumineux")
        z.writestr(entry(MANIFEST), payload)
    return verify(archive)


def read_manifest(z):
    infos = z.infolist()
    need(2 <= len(infos) <= MAX_FILES + 1, "Nombre d’entrées invalide")
    names = [e.filename for e in infos]
    need(len(set(names)) == len(names) and MANIFEST in names, "Inventaire absent ou doublon")
    need(z.getinfo(MANIFEST).file_size <= MAX_MANIFEST, "Inventaire trop volumineux")
    need(sum(e.file_size for e in infos if e.filename != MANIFEST) <= MAX_BYTES, "Archive trop volumineuse")
    for e in infos:
        need(e.orig_filename == e.filename and stat.S_ISREG(e.external_attr >> 16),
             "Entrée non ordinaire")
    manifest = json.loads(z.read(MANIFEST))
    need(isinstance(manifest, dict) and manifest.get("format") == 1, "Version d’inventaire inconnue")
    files = manifest.get("files")
    need(isinstance(files, list) and all(isinstance(f, dict) and set(f) == {"path", "size", "sha256"}
                                         for f in files), "Inventaire mal formé")
    validate_names(files)
    need({f["path"] for f in files} | {MANIFEST} == set(names), "Contenu différent de l’inventaire")
    for f in files:
        need(type(f["size"]) is int and f["size"] == z.getinfo(f["path"]).file_size, "Taille différente")
        need(isinstance(f["sha256"], str) and re.fullmatch(r"[a-f0-9]{64}", f["sha256"]), "Empreinte invalide")
    return files


def check(z, files, destination=None):
    for f in files:
        with z.open(f["path"]) as src:
            if destination is None:
                size, sha = measure(src)
            else:
                target = safe_path(destination.joinpath(*file_name(f["path"])))
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open("xb") as dst:
                    size, sha = measure(src, dst)
            need((size, sha) == (f["size"], f["sha256"]), f"Contenu corrompu : {f['path']}")
    return len(files)


def verify(archive):
    with zipfile.ZipFile(safe_path(archive), "r") as z:
        return check(z, read_manifest(z))


def restore(archive, destination):
    destination = safe_path(destination)
    need(destination.parent.is_dir(), "Parent de la destination absent")
    need(not destination.exists(), "Le dossier de destination existe déjà")
    with zipfile.ZipFile(safe_path(archive), "r") as z:
        files = read_manifest(z)
        check(z, files)  # No materialization before checking all payloads.
        destination.mkdir()  # Exclusive creation; no preexisting destination may be modified.
        return check(z, files, destination)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    b = sub.add_parser("backup")
    b.add_argument("source", type=Path)
    b.add_argument("archive", type=Path)
    v = sub.add_parser("verify")
    v.add_argument("archive", type=Path)
    r = sub.add_parser("restore")
    r.add_argument("archive", type=Path)
    r.add_argument("destination", type=Path)
    a = parser.parse_args(argv)
    try:
        if a.action == "backup":
            count = backup(a.source, a.archive)
        elif a.action == "verify":
            count = verify(a.archive)
        else:
            count = restore(a.archive, a.destination)
    except (OSError, ValueError, UnicodeError, zipfile.BadZipFile, RuntimeError, NotImplementedError) as e:
        print(f"Échec : {e}. Ne pas utiliser une sortie partielle.", file=sys.stderr)
        return 2
    print(f"{a.action} : {count} fichier(s) vérifié(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
