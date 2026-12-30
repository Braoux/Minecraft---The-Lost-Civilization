#!/usr/bin/env python3
"""Prepare the exact TLC alpha release locally; delegate gameplay to its existing guarded launcher."""
from __future__ import annotations

import argparse
import hashlib
import io
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent.parent
RELEASE = "0.3.5"
ARCHIVE_NAME = "The-Lost-Civilization-Alpha-0.3.5.zip"
ARCHIVE_SIZE = 13_548_518
ARCHIVE_SHA256 = "94d2f902cf15f828fa0f8afe4877fc5aeab5873d0f3e3a4654d936cb05dbde55"
PART_SIZE = 524_286
PART_COUNT = 26
FILES = {
    "Arreter-alpha.cmd": (234, "994b0c4b2e2a37bf1a31d6ecbdbbfcb14238856af5a6213dd4ead88adbf074a2"),
    "LIRE-MOI.txt": (2742, "252b846fa1ed53b5260a262ab611fbbc3ef7a821e9c1f83777901650812f04e7"),
    "Lancer-alpha.cmd": (236, "97fe5d3e19b2da5f92a0f9de06c9e499d29e702f010ccc4fb2ad04ec7a2bff04"),
    "Sauvegarder-alpha.cmd": (238, "71d60ad4607ad2beb03fd0b5eb11db5fb8c2c55c38cdd94b39143d8cae2d1e6b"),
    "alpha-launch.py": (29246, "8b4b267364fda6bf1e4cf27017227fa8f9a54d565b2c52ffb14ee3d7456dbb09"),
    "alpha-release.json": (9867, "525787dc5744e27b0f0ce7fa25aa5fff1d2bb5dfc812b036b826dc6273e1fd0d"),
    "alpha-world.zip": (13573905, "87cff725c94529641a3f1c68e3c9312fb77603edc0c1ed39d7e16ea2dc37b12c"),
    "tlc-alpha-core.mrpack": (2070, "bb131536dd0024e3bed59836cab048b29adf9150ece062279c9b8d2209fb539e"),
}
EULA_MARKER = b"Minecraft EULA accepted by local operator\n"


class Refused(Exception):
    pass


def require(condition, message):
    if not condition:
        raise Refused(message)


def is_plain(path, directory=False):
    s = path.lstat()
    return (stat.S_ISDIR(s.st_mode) if directory else stat.S_ISREG(s.st_mode)) and not (
        getattr(s, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    ) and not path.is_symlink()


def read_exact(path, size):
    require(is_plain(path), "Fichier non ordinaire ; installation refusée.")
    require(path.stat().st_size == size, "Taille de fichier divergente.")
    with path.open("rb") as f:
        data = f.read(size + 1)
    require(len(data) == size, "Taille de fichier divergente.")
    return data


def check_bytes(data, expected):
    size, digest = expected
    require(len(data) == size and hashlib.sha256(data).hexdigest() == digest,
            "Empreinte invalide ; ne pas utiliser une autre archive ou régénérer le monde.")


def validate_install(target):
    require(is_plain(target, True), "Dossier de livraison non ordinaire.")
    require({p.name for p in target.iterdir()} == set(FILES), "Dossier de livraison divergent ; conserver les données.")
    for name, spec in FILES.items():
        check_bytes(read_exact(target / name, spec[0]), spec)


def bundled_archive(root):
    """Reassemble the exact binary archive tracked in Git, without modifying its parts."""
    directory = root / "delivery" / ("alpha-" + RELEASE)
    require(directory.parent.exists() and directory.exists(), "Carte prédéfinie absente ; récupérer un clone complet du dépôt.")
    require(is_plain(directory.parent, True) and is_plain(directory, True), "Dossier de carte prédéfinie non ordinaire.")
    names = [f"part-{i:02d}.part" for i in range(PART_COUNT)]
    require({p.name for p in directory.iterdir()} == set(names), "Carte prédéfinie incomplète ; récupérer un clone complet du dépôt.")
    parts = []
    for i, name in enumerate(names):
        size = PART_SIZE if i < PART_COUNT - 1 else ARCHIVE_SIZE - PART_SIZE * (PART_COUNT - 1)
        parts.append(read_exact(directory / name, size))
    data = b"".join(parts)
    check_bytes(data, (ARCHIVE_SIZE, ARCHIVE_SHA256))
    return data


def verify_clone(root):
    """Check only the pinned public reference and prepared clone files, never write."""
    state = root / ".tlc"
    target = state / ("alpha-" + RELEASE)
    lock = state / "prepare.lock"

    def check_state():
        if state.exists() or state.is_symlink():
            require(is_plain(state, True), "Dossier .tlc non ordinaire.")
        require(not lock.exists() and not lock.is_symlink(),
                "Préparation en cours ou verrou résiduel ; conserver les fichiers.")

    # This command is intentionally read-only, including on an empty clone.
    # Do not acquire a preparation lock or create .tlc; refuse observed locks.
    check_state()
    bundled_archive(root)
    check_state()
    # The separately published guest pack is another public delivery artifact.
    # Do not let verification of the enclosing archive hide a damaged local copy.
    client_parent = root / "delivery" / "client"
    client_release = client_parent / RELEASE
    client_pack = client_release / "tlc-alpha-core.mrpack"
    require(all(p.exists() and is_plain(p, True) for p in (client_parent, client_release)),
            "Dossier du pack client direct absent ou non ordinaire.")
    require(client_pack.exists() and is_plain(client_pack),
            "Pack client direct absent ou non ordinaire.")
    spec = FILES["tlc-alpha-core.mrpack"]
    check_bytes(read_exact(client_pack, spec[0]), spec)
    check_state()
    prepared = target.exists() or target.is_symlink()
    if prepared:
        validate_install(target)
    check_state()
    return prepared


def export_client_pack(root, destination):
    """Export the exact public client manifest only; never prepare or open a world."""
    root = root.resolve(strict=True)
    require(destination.is_absolute(), "Dossier de destination absolu requis.")
    def check_destination(path):
        # Refuse symlink/reparse ancestors rather than following an alias to other data.
        require(all(is_plain(p, True) for p in (path, *path.parents)),
                "Dossier de destination non ordinaire.")
        resolved = path.resolve(strict=True)
        require(resolved != root and root not in resolved.parents,
                "Exporter uniquement vers un dossier distinct du clone.")
        return resolved

    destination = check_destination(destination)
    original = destination.stat()
    raw = bundled_archive(root)
    name = "tlc-alpha-core.mrpack"
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names = z.namelist()
        require(len(names) == len(FILES) and set(names) == set(FILES),
                "Membres ZIP divergents.")
        member = z.getinfo(name)
        spec = FILES[name]
        require(not member.is_dir() and member.file_size == spec[0], "Pack client divergent.")
        data = z.read(member)
        check_bytes(data, spec)
    require(check_destination(destination) == destination and
            os.path.samestat(original, destination.stat()),
            "Dossier de destination modifié ; export refusé.")
    target = destination / name
    # Exclusive creation; a conflict or incomplete write never triggers cleanup
    # or an overwrite. Reuse an already identical, ordinary file only.
    if target.exists() or target.is_symlink():
        check_bytes(read_exact(target, spec[0]), spec)
        return False
    try:
        with target.open("xb") as out:
            out.write(data)
    except FileExistsError as e:
        raise Refused("Export concurrent ; conserver le fichier existant.") from e
    check_bytes(read_exact(target, spec[0]), spec)
    return True


def prepare(root, archive, *, existing_only=False):
    state = root / ".tlc"
    target = state / ("alpha-" + RELEASE)
    missing = ("Aucune livraison alpha préparée dans ce clone. "
               "Préparer séparément les fichiers du clone avec python -B launch/play.py prepare ; "
               "ne pas supprimer ou remplacer le volume.")
    locked = "Préparation déjà en cours ou verrou résiduel ; conserver les fichiers et demander un diagnostic."
    if state.exists() or state.is_symlink():
        require(is_plain(state, True), "Dossier .tlc non ordinaire.")
    else:
        # Stop/status/backup never prepare a release. On a new clone even the
        # empty state directory must remain absent.
        require(not existing_only, missing)
        try:
            state.mkdir()
        except FileExistsError:
            require(is_plain(state, True), "Dossier .tlc non ordinaire.")
    lock = state / "prepare.lock"
    if existing_only and not target.exists() and not target.is_symlink():
        # No transient lock in an unprepared clone. An observed existing lock
        # remains a refusal, never an invitation to erase it or force prepare.
        require(not lock.exists() and not lock.is_symlink(), locked)
        raise Refused(missing)
    try:
        lock.mkdir()
    except FileExistsError as e:
        raise Refused(locked) from e
    try:
        if target.exists() or target.is_symlink():
            validate_install(target)
            if not existing_only and (archive.exists() or archive.is_symlink()):
                check_bytes(read_exact(archive, ARCHIVE_SIZE), (ARCHIVE_SIZE, ARCHIVE_SHA256))
            return target
        require(not existing_only, missing)
        if archive.exists() or archive.is_symlink():
            raw = read_exact(archive, ARCHIVE_SIZE)
            check_bytes(raw, (ARCHIVE_SIZE, ARCHIVE_SHA256))
        else:
            require(archive == root / ARCHIVE_NAME, "Archive explicitement demandée absente ; aucun repli sur un autre monde.")
            raw = bundled_archive(root)
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            names = z.namelist()
            require(len(names) == len(FILES) and set(names) == set(FILES), "Membres ZIP divergents.")
            with tempfile.TemporaryDirectory(prefix="prepare-", dir=state) as tmp:
                staging = Path(tmp) / "release"
                staging.mkdir()
                for name, spec in FILES.items():
                    member = z.getinfo(name)
                    require(not member.is_dir() and member.file_size == spec[0], "Membre ZIP incorrect.")
                    data = z.read(member)
                    check_bytes(data, spec)
                    with (staging / name).open("xb") as f:
                        f.write(data)
                validate_install(staging)
                require(not target.exists() and not target.is_symlink(), "Installation concurrente ; aucune modification.")
                staging.rename(target)
        return target
    finally:
        lock.rmdir()


def ensure_eula(state):
    marker = state / "eula-accepted.txt"
    if marker.exists() or marker.is_symlink():
        require(read_exact(marker, len(EULA_MARKER)) == EULA_MARKER, "Marqueur EULA divergent.")
        return
    print("Lire et accepter personnellement https://www.minecraft.net/eula avant de lancer Minecraft.")
    require(input("J'accepte les conditions Minecraft (saisir OUI) : ").strip() == "OUI", "EULA non acceptée ; aucun serveur lancé.")
    with marker.open("xb") as f:
        f.write(EULA_MARKER)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("prepare", "verify", "export-client", "start", "stop", "status", "backup"), default="prepare", nargs="?")
    p.add_argument("--archive", type=Path, default=ROOT / ARCHIVE_NAME)
    p.add_argument("--output-dir", type=Path, help="Dossier existant hors clone pour export-client uniquement")
    args = p.parse_args(argv)
    try:
        if args.action == "export-client":
            require(args.archive.absolute() == ROOT / ARCHIVE_NAME,
                    "L’export utilise uniquement la référence publique intégrée.")
            require(args.output_dir is not None, "Indiquer --output-dir vers un dossier existant hors clone.")
            created = export_client_pack(ROOT, args.output_dir.absolute())
            print("TLC alpha 0.3.5 : pack client exact " + ("exporté." if created else "déjà présent, inchangé."))
            print("Aucun monde, serveur, fichier de joueur ou EULA préparé. Compatibilité en jeu non vérifiée.")
            return 0
        require(args.output_dir is None, "--output-dir réservé à export-client.")
        if args.action == "verify":
            require(args.archive.absolute() == ROOT / ARCHIVE_NAME,
                    "La vérification du clone utilise uniquement la carte publique intégrée.")
            prepared = verify_clone(ROOT)
            status = "préparation locale exacte" if prepared else "préparation locale absente"
            print(f"TLC alpha {RELEASE} : référence publique et pack client direct exacts ; {status}.")
            print("Aucune modification de fichier, de monde joué ou de volume. "
                  "Le démarrage, la sauvegarde et la compatibilité en jeu ne sont pas vérifiés.")
            return 0
        if args.action != "prepare":
            require(os.name == "nt", "Le lanceur hôte alpha exact exige Windows et Docker Desktop. Préparation hors jeu possible sur Linux.")
            require(sys.version_info >= (3, 11), "Python 3.11+ requis pour le lanceur alpha.")
        target = prepare(ROOT, args.archive.absolute(), existing_only=args.action in ("stop", "status", "backup"))
        if args.action == "prepare":
            print("TLC alpha 0.3.5 : carte de départ et fichiers vérifiés. Pack Prism : .tlc/alpha-0.3.5/tlc-alpha-core.mrpack")
            return 0
        if args.action == "start":
            ensure_eula(target.parent)
        # The alpha launcher owns Docker permissions, world seeding, process lock, lifecycle and backups.
        # Do not recreate, reset, expose or migrate its world here.
        validate_install(target)
        return subprocess.call([sys.executable, str(target / "alpha-launch.py"), args.action], cwd=target)
    except (Refused, OSError, zipfile.BadZipFile, EOFError, KeyboardInterrupt) as e:
        print("TLC : " + (str(e) if isinstance(e, Refused) else "Opération refusée ; conserver les fichiers, le volume et les sauvegardes."), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
