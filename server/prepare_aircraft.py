"""Prepare the aircraft candidate in a NEW private directory from a closed alpha TAR.

Never starts Docker, mutates the current container or volume, or promotes a copy.
The operator must own the archive and confirm it is a fresh, stopped alpha backup.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import sys
import tarfile

from alpha_backup_check import inventory
from alpha_tar_restore import read_sidecar, verify_or_restore
from world_backup import need, safe_path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pack"))
from build_aircraft import NAME, load_inputs, pack_bytes

PROJECT = "tlc-aircraft-copy-r1"
PORT = 25580
IMAGE = "docker.io/itzg/minecraft-server:2026.12.0-java21@sha256:b3f2444c7103216e6786d4bc4803881263e56a6820e2177db903fd2d7425a456"


def roster(value):
    names = value.split(",")
    need(1 <= len(names) <= 4 and all(re.fullmatch(r"[A-Za-z0-9_]{3,16}", n) for n in names)
         and len({n.casefold() for n in names}) == len(names), "1 à 4 pseudos Java distincts requis")
    return ",".join(names)


def compose(names, password):
    names = roster(names)
    return {
        "name": PROJECT,
        "services": {"minecraft": {
            "image": IMAGE, "restart": "no",
            "ports": [f"127.0.0.1:{PORT}:25565"],
            "environment": {
                "EULA": "${EULA:-FALSE}", "TYPE": "MODRINTH",
                "MODRINTH_MODPACK": "/pack/" + NAME, "MODRINTH_LOADER": "neoforge",
                "VERSION": "1.21.1", "NEOFORGE_VERSION": "21.1.268",
                "LEVEL": "world", "MEMORY": "4G", "ONLINE_MODE": "TRUE",
                "ENFORCE_SECURE_PROFILE": "TRUE", "ENABLE_WHITELIST": "TRUE",
                "ENFORCE_WHITELIST": "TRUE", "WHITELIST": names,
                "MAX_PLAYERS": "4", "VIEW_DISTANCE": "8", "SIMULATION_DISTANCE": "6",
                "ALLOW_FLIGHT": "TRUE", "ENABLE_RCON": "TRUE", "RCON_PASSWORD": password,
            },
            "volumes": [
                {"type": "bind", "source": "./data", "target": "/data",
                 "bind": {"create_host_path": False}},
                {"type": "bind", "source": "./" + NAME, "target": "/pack/" + NAME,
                 "read_only": True, "bind": {"create_host_path": False}},
            ],
        }},
    }


def write_new(path, data):
    with path.open("xb") as f:
        f.write(data)


def prepare(archive, target, whitelist, *, selected=None):
    whitelist = roster(whitelist)
    source, target = safe_path(archive), safe_path(target)
    need(target.parent.is_dir() and not target.exists() and not target.is_symlink(),
         "Destination existante ou parent absent ; ne pas écraser la copie")
    need(not source.is_relative_to(target), "Archive dans la destination")
    pack = pack_bytes(*load_inputs())
    digest = read_sidecar(source)
    # Verify first, then restore and verify again using the previously observed digest.
    verify_or_restore(source, expected=digest)
    if selected is not None:
        need(inventory(selected[0]) == selected, "Sélection de sauvegarde modifiée")
    target.mkdir(mode=0o700)
    (target / "data").mkdir(mode=0o700)
    report = verify_or_restore(source, target / "data/world", expected=digest)
    if selected is not None:
        need(inventory(selected[0]) == selected, "Sélection de sauvegarde modifiée")
    write_new(target / NAME, pack)
    receipt = {"source_sha256": digest, "world_files": report["files"],
               "world_bytes": report["bytes"], "pack_sha256": hashlib.sha256(pack).hexdigest(),
               "scope": "isolated-candidate-only", "runtime_verified": False}
    write_new(target / "receipt.json", (json.dumps(receipt, indent=2) + "\n").encode())
    # Last file: no usable Compose configuration on partial restore.
    cfg = compose(whitelist, secrets.token_hex(24))
    write_new(target / "compose.json", (json.dumps(cfg, indent=2) + "\n").encode())
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--whitelist", required=True, help="pseudos Minecraft Java séparés par des virgules")
    parser.add_argument("--archive", type=Path, help="TAR arrêté + son fichier .sha256 ; sinon dernier TAR local")
    args = parser.parse_args()
    try:
        need(os.name == "nt" and sys.version_info >= (3, 11), "Windows/Python 3.11+ requis")
        local = safe_path(Path(os.environ["LOCALAPPDATA"]))
        target = local / "TLC-Campaign-Aircraft-R1"
        selected = None
        if args.archive is None:
            selected = inventory(local / "TLC-Campaign-Alpha" / "backups")
            source = selected[0] / selected[3]
        else:
            source = args.archive
        print("Cette préparation utilise une copie de la sauvegarde, pas le serveur actuel.")
        need(input("Confirmer que le TAR vient de votre alpha arrêtée et vient d'être sauvegardé (OUI) : ").strip() == "OUI",
             "Préparation annulée")
        receipt = prepare(source, target, args.whitelist, selected=selected)
        print(f"Copie préparée ({receipt['world_files']} fichiers), aucun serveur lancé : {target}")
        print(f"Importer {target / NAME} dans une nouvelle instance Prism.")
        print("Suivre docs/alpha-aircraft.md pour l'essai local sur le port 25580.")
        return 0
    except (OSError, KeyError, ValueError, tarfile.TarError, UnicodeError, EOFError, KeyboardInterrupt) as e:
        print("TLC : préparation refusée. Conserver la sauvegarde et tout dossier partiel ; " +
              (str(e) if isinstance(e, ValueError) else "demander un diagnostic."), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
