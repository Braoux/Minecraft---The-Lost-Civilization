"""Verify/restore the player's closed alpha TAR into a NEW local folder only.

Consumes Docker cp's uncompressed world TAR and launcher .tar.sha256 sidecar.
No Docker commands, no active volume, no network, no lineage or game validation.
The archive and destination parent must be local and under exclusive operator control.
"""
import argparse
import hashlib
import os
from pathlib import Path
import re
import stat
import sys
import tarfile
import unicodedata

from world_backup import BLOCK, file_name, measure, need, safe_path

MAX_ARCHIVE = 8 * 1024**3
MAX_ENTRIES = 100_000
MAX_META = 1 << 20
DIGEST = re.compile(r"[a-f0-9]{64}")


def regular(path):
    path = safe_path(path)
    st = path.lstat()
    need(stat.S_ISREG(st.st_mode) and st.st_nlink == 1, "Fichier source non ordinaire")
    return path, st


def identity(st):
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns


def hash_file(fp):
    fp.seek(0)
    size, digest = measure(fp)
    return size, digest


def read_sidecar(archive):
    path, before = regular(archive.with_suffix(archive.suffix + ".sha256"))
    need(0 < before.st_size <= 4096, "Empreinte absente ou trop volumineuse")
    with path.open("rb") as fp:
        need(identity(os.fstat(fp.fileno())) == identity(before), "Empreinte modifiée")
        raw = fp.read(4097)
        need(identity(os.fstat(fp.fileno())) == identity(before), "Empreinte modifiée")
    need(identity(path.lstat()) == identity(before), "Empreinte remplacée")
    # Launcher writes two spaces, exact basename and one newline (Windows CRLF accepted).
    match = re.fullmatch(rb"([a-f0-9]{64})  ([^\r\n]+)\r?\n", raw)
    need(match is not None and match[2].decode("utf-8") == archive.name, "Empreinte ou nom divergent")
    return match[1].decode("ascii")


def raw_preflight(fp, archive_size):
    """Bound extension-header allocations before tarfile interprets metadata.

    PAX times/ownership and GNU long names are harmless (no metadata applied).
    Reject PAX size overrides, sparse metadata and unsupported raw types.
    """
    fp.seek(0)
    offset = count = metadata = consecutive = 0
    controls = (tarfile.XHDTYPE, tarfile.GNUTYPE_LONGNAME)
    ordinary = (tarfile.REGTYPE,tarfile.AREGTYPE,tarfile.DIRTYPE)
    while offset + 512 <= archive_size:
        block = fp.read(512)
        need(len(block) == 512, "En-tête tronqué")
        if not any(block):
            need(archive_size-offset >= 1024, "Fin TAR tronquée")
            while suffix := fp.read(BLOCK):
                need(not suffix.strip(b"\0"), "Données après la fin TAR")
            fp.seek(0)
            return
        info = tarfile.TarInfo.frombuf(block,"utf-8","surrogateescape")
        count += 1
        need(count <= 2*MAX_ENTRIES and info.size >= 0 and
             info.type in ordinary+controls, "Type ou nombre d'en-têtes refusé")
        padded = (info.size+511)//512*512
        need(offset+512+padded <= archive_size, "Archive tronquée")
        if info.type in controls:
            consecutive += 1
            need(consecutive <= 2, "En-têtes de contrôle en chaîne")
            metadata += info.size
            need(0 < info.size <= 65536 and metadata <= MAX_META, "Métadonnées TAR excessives")
            data = fp.read(info.size)
            if info.type == tarfile.XHDTYPE:
                # Parse PAX record lengths before inspecting keys.
                pos=0; keys=set()
                while pos<len(data):
                    space=data.find(b" ",pos,min(len(data),pos+12))
                    need(space>pos and data[pos:space].isdigit(), "PAX invalide")
                    length=int(data[pos:space]);end=pos+length
                    need(space+1<end<=len(data) and data[end-1:end]==b"\n", "PAX invalide")
                    key,sep,_=data[space+1:end-1].partition(b"=")
                    need(sep and key in {b"path",b"mtime",b"atime",b"ctime",b"uid",b"gid",b"uname",b"gname"}
                         and key not in keys, "PAX non pris en charge")
                    keys.add(key)
                    pos=end
            fp.seek(padded-info.size,os.SEEK_CUR)
        else:
            consecutive=0
            fp.seek(padded,os.SEEK_CUR)
        offset+=512+padded
    raise ValueError("Fin TAR absente")


def scan(tf, fp, archive_size):
    """Validate all effective names/types, including implicit parent collisions."""
    entries, folded, kinds = {}, {}, {}
    total = 0
    for member in tf:
        need(len(entries) < MAX_ENTRIES, "Trop d'entrées")
        name = member.name
        # tarfile normalizes the trailing slash of a directory; no other normalization.
        need(not any(0xD800 <= ord(c) <= 0xDFFF for c in name), "Nom non UTF-8")
        parts = file_name(name)
        need(parts[0] == "world", "Entrée hors monde")
        if len(parts)>1 and parts[1].casefold()=="session.lock":
            need(name=="world/session.lock" and member.isfile(), "Verrou de session invalide")
        need(name not in entries and len(parts) <= 64, "Doublon ou profondeur excessive")
        need(member.type in (tarfile.REGTYPE, tarfile.AREGTYPE, tarfile.DIRTYPE)
             and not member.issparse(), "Type TAR interdit")
        need(not member.isdir() or member.size == 0, "Répertoire non vide dans l'en-tête")
        need(member.size >= 0 and (len(parts) > 1 or member.isdir()), "Entrée racine invalide")
        for i in range(1, len(parts) + 1):
            prefix = "/".join(parts[:i])
            key = unicodedata.normalize("NFC", prefix).casefold()
            need(folded.setdefault(key, prefix) == prefix, "Collision de noms")
            is_dir = i < len(parts) or member.isdir()
            need(kinds.setdefault(prefix, is_dir) == is_dir, "Conflit fichier/répertoire")
        total += member.size
        need(total <= MAX_ARCHIVE and len(kinds) <= MAX_ENTRIES, "Contenu trop volumineux")
        need(member.offset_data + member.size <= archive_size, "Archive tronquée")
        entries[name] = member
    level = entries.get("world/level.dat")
    need(level is not None and level.isfile() and level.size > 0, "level.dat absent ou vide")
    lock = entries.get("world/session.lock")
    need(lock is None or lock.isfile(), "Verrou de session invalide")
    # tarfile accepts missing end markers; insist on two zero blocks and no hidden suffix.
    end = tf.offset
    need(end % 512 == 0 and archive_size - end >= 1024, "Fin TAR tronquée")
    fp.seek(end)
    while block := fp.read(BLOCK):
        need(not block.strip(b"\0"), "Données après la fin TAR")
    return entries


def verify_or_restore(source, destination=None, expected=None):
    source, before = regular(source)
    need(0 < before.st_size <= MAX_ARCHIVE and before.st_size % 512 == 0, "Taille TAR invalide")
    digest = read_sidecar(source)
    if expected is not None:
        need(DIGEST.fullmatch(expected) and digest == expected, "Empreinte attendue divergente")
    if destination is not None:
        destination = safe_path(destination)
        need(destination.parent.is_dir() and not destination.exists() and not destination.is_symlink(),
             "Destination déjà présente ou parent absent")
    with source.open("rb") as fp:
        need(identity(os.fstat(fp.fileno())) == identity(before), "Source remplacée")
        need(hash_file(fp) == (before.st_size, digest), "Empreinte TAR divergente")
        raw_preflight(fp,before.st_size)
        with tarfile.open(fileobj=fp, mode="r:") as tf:
            entries = scan(tf, fp, before.st_size)
            # Never accept a partially initialized folder as a successful restoration.
            if destination is not None:
                destination.mkdir(mode=0o700)
            files = total = 0
            for name, member in sorted(entries.items()):
                if name in ("world", "world/session.lock"):
                    continue
                target = None if destination is None else destination.joinpath(*name.split("/")[1:])
                if member.isdir():
                    if target is not None:
                        safe_path(target).mkdir(mode=0o700,parents=True,exist_ok=True)
                    continue
                stream = tf.extractfile(member)
                need(stream is not None, "Flux TAR absent")
                with stream:
                    if target is None:
                        size, sha = measure(stream)
                    else:
                        safe_path(target.parent).mkdir(mode=0o700,parents=True,exist_ok=True)
                        with safe_path(target).open("xb") as out:
                            size, sha = measure(stream,out)
                            out.flush()
                            os.fsync(out.fileno())
                        with safe_path(target).open("rb") as restored:
                            need(measure(restored) == (size, sha), "Relecture de copie divergente")
                need(size == member.size, "Membre tronqué")
                files += 1
                total += size
        need(hash_file(fp) == (before.st_size,digest) and
             identity(os.fstat(fp.fileno())) == identity(before) and
             identity(source.lstat()) == identity(before), "Source changée pendant l'opération")
        need(read_sidecar(source) == digest, "Empreinte changée pendant l'opération")
    return {"files":files, "bytes":total, "session_lock_omitted": "world/session.lock" in entries}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("--restore-to",type=Path, help="Nouveau dossier local de monde ; jamais un volume actif")
    parser.add_argument("--sha256",help="Empreinte préalablement consignée (optionnelle)")
    args=parser.parse_args()
    try:
        report = verify_or_restore(args.archive,args.restore_to,args.sha256)
    except (OSError,ValueError,TypeError,tarfile.TarError,UnicodeError,EOFError,RecursionError):
        print("REFUS : archive ou cible non confirmée. Ne pas utiliser une sortie partielle.",file=sys.stderr)
        return 2
    print("TAR vérifié ; " + ("copie locale relue" if args.restore_to else "aucune copie créée") +
          f" ; {report['files']} fichiers, {report['bytes']} octets ; "
          "aucune validation de lignée, de Docker ou de Minecraft.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
