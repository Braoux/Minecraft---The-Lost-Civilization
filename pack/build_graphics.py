"""Generate isolated client-only TLC graphics candidates for Prism, without touching alpha worlds."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import re
from urllib.parse import quote
import zipfile

from build import build, require

HERE = Path(__file__).resolve().parent
VERSION = "0.3.5-graphics-r1"
DEP = {"minecraft": "1.21.1", "neoforge": "21.1.268"}
SIDE = {"client": "required", "server": "unsupported"}
PINS = {
    "sodium": ("AANobbMI", "S3DUMfBo", "mods/sodium-neoforge-0.8.12+mc1.21.1.jar", ()),
    "particular": ("pYFUU6cq", "uxteaTuj", "mods/particular-1.21.1-NeoForge-1.6.3.jar", ()),
    "etf": ("BVzZfTc1", "B3V6gc0V", "mods/entity_texture_features-7.2.11-1.21-neoforge.jar", ()),
    "emf": ("4I1XuqiY", "u8G9bycc", "mods/entity_model_features-3.3.17-1.21-neoforge.jar", ("BVzZfTc1",)),
    "fresh-animations": ("50dA9Sha", "Mhvuk1Hn", "resourcepacks/FreshAnimations_v1.11.3_1.20+.zip", ()),
    "yacl": ("1eAoo2KR", "7TVdVtxF", "mods/yet_another_config_lib_v3-3.8.2+1.21.1-neoforge.jar", ()),
    "better-clouds": ("5srFLIaK", "UvRCtZxT", "mods/better-clouds-1.13.11+1.21.1-neoforge.jar", ("1eAoo2KR",)),
}
FLUIDE = ("sodium",)
IMMERSION = FLUIDE + ("particular", "etf", "emf", "fresh-animations")
HORIZON = IMMERSION + ("yacl", "better-clouds")
PROFILES = {"fluide": FLUIDE, "immersion": IMMERSION, "horizon": HORIZON}


def load_inputs():
    return tuple(json.loads((HERE / name).read_text(encoding="utf-8"))
                 for name in ("core.index.json", "graphics.lock.json"))


def validate_lock(lock):
    require(set(lock) == set(PINS), "graphics lock membership")
    for key, (project, version, path, deps) in PINS.items():
        row = lock[key]
        require(set(row) == {"project_id", "version_id", "version", "license",
                             "required_projects", "file"}, "graphics lock fields")
        require((row["project_id"], row["version_id"]) == (project, version), "pinned project/version")
        require(row["required_projects"] == list(deps), "required dependency closure")
        require(bool(row["version"]) and bool(row["license"]), "artifact attribution")
        f = row["file"]
        require(set(f) == {"path", "fileSize", "hashes", "env", "downloads"}, "artifact fields")
        require(f["path"] == path and f["env"] == SIDE, "client-only exact path")
        require(type(f["fileSize"]) is int and 0 < f["fileSize"] <= 4 << 20, "file size")
        require(set(f["hashes"]) == {"sha1", "sha512"}, "artifact hashes")
        for alg, count in (("sha1", 40), ("sha512", 128)):
            require(re.fullmatch(r"[a-f0-9]{%s}" % count, f["hashes"][alg]), "hash format")
        url = f"https://cdn.modrinth.com/data/{project}/versions/{version}/{quote(path.split('/')[-1])}"
        require(f["downloads"] == [url], "canonical official CDN URL")


def index_for(base, lock, profile):
    build(base, "core")  # validates original core without changing it
    require(base["dependencies"] == DEP, "runtime")
    validate_lock(lock)
    require(profile in PROFILES, "unknown profile")
    keys = PROFILES[profile]
    projects = {lock[k]["project_id"] for k in keys}
    require(all(set(lock[k]["required_projects"]) <= projects for k in keys), "missing dependency")
    require("fresh-animations" not in keys or {"emf", "etf"} <= set(keys), "model/texture support")
    entries = [*base["files"], *(lock[k]["file"] for k in keys)]
    require(len(entries) == len({f["path"] for f in entries}), "duplicate path")
    require([f for f in entries if f["env"]["server"] != "unsupported"] == base["files"], "server parity")
    return {
        "formatVersion": 1, "game": "minecraft",
        "name": f"TLC Alpha 0.3.5 - Graphismes {profile.capitalize()} (candidat)",
        "versionId": f"{VERSION}-{profile}",
        "summary": "Client uniquement; Core identique, sans shader; nouveau profil Prism.",
        "dependencies": DEP.copy(),
        "files": entries,
    }


def options_for(profile):
    # Minimal new-instance options; do not overwrite options.txt of a current player.
    data = ["renderDistance:8", "simulationDistance:6", "maxFps:60"]
    if "fresh-animations" in PROFILES[profile]:
        filename = PINS["fresh-animations"][2].split("/")[-1]
        data.extend(["resourcePacks:" + json.dumps(["vanilla", "file/" + filename], separators=(",", ":")),
                     "incompatibleResourcePacks:[]"])
    return "\n".join(data) + "\n"


def pack_bytes(index, profile):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as archive:
        for path, data in (
            ("modrinth.index.json", json.dumps(index, sort_keys=True, indent=2) + "\n"),
            ("client-overrides/options.txt", options_for(profile)),
        ):
            member = zipfile.ZipInfo(path)
            member.create_system = 3
            archive.writestr(member, data)
    return buf.getvalue()


def packs(base, lock):
    result = {}
    for profile in PROFILES:
        index = index_for(base, lock, profile)
        archive = pack_bytes(index, profile)
        require(archive == pack_bytes(index, profile), "non-reproducible archive")
        with zipfile.ZipFile(io.BytesIO(archive)) as z:
            require(z.namelist() == ["modrinth.index.json", "client-overrides/options.txt"], "unexpected ZIP members")
            require(json.loads(z.read("modrinth.index.json")) == index, "manifest round-trip")
            require(z.read("client-overrides/options.txt").decode() == options_for(profile), "options round-trip")
        result[profile] = archive
    return result


def verify_artifacts(base, lock, directory):
    """Optional offline verification against real downloaded files, never run or redistribute."""
    index = index_for(base, lock, "horizon")
    for entry in index["files"]:
        path = directory / entry["path"].split("/")[-1]
        require(path.is_file() and not path.is_symlink(), f"missing artifact: {path.name}")
        require(path.stat().st_size == entry["fileSize"], f"size mismatch: {path.name}")
        raw = path.read_bytes()
        for algorithm, expected in entry["hashes"].items():
            require(hashlib.new(algorithm, raw).hexdigest() == expected, f"hash mismatch: {path.name}")
    print(f"{len(index['files'])} artifact sizes and both hashes verified.")


# Publication is deliberately narrower than a generic file writer. Only complete
# reviewed R1/R2 output filenames are accepted; no game/world file is opened.
R1_OUTPUTS = frozenset(f"tlc-alpha-0.3.5-graphics-{p}.mrpack" for p in PROFILES)
R2_OUTPUTS = frozenset(f"tlc-alpha-0.3.5-graphics-r2-{p}.mrpack"
                       for p in ("fluide", "immersion", "qualite", "panorama"))
LAB_OUTPUT = "graphics-lab/tlc-unified-graphics-r2-lab.mrpack"
MAX_OUTPUT_BYTES = 1 << 20


def _lstat_missing(path):
    try:
        return path.lstat()
    except FileNotFoundError:
        return None


def _plain_stat(info, directory):
    kind = stat.S_ISDIR if directory else stat.S_ISREG
    return (info is not None and kind(info.st_mode)
            and not (getattr(info, "st_file_attributes", 0)
                     & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0))
            and info.st_ino != 0
            and (directory or info.st_nlink == 1))


def _same_plain(path, original, directory):
    current = _lstat_missing(path)
    require(_plain_stat(current, directory) and os.path.samestat(original, current),
            "Destination modifiée ou non ordinaire ; conserver les fichiers.")
    return current


def _read_identical(path, expected, original):
    current = _same_plain(path, original, False)
    require(current.st_size == len(expected), "Fichier de sortie existant différent.")
    with path.open("rb") as stream:
        seen = stream.read(len(expected) + 1)
    after = _same_plain(path, original, False)
    require(after.st_size == len(expected) and seen == expected,
            "Fichier de sortie existant différent.")


def _require_output_syntax(path, *, windows):
    require(".." not in path.parts, "Dossier de sortie invalide.")
    if not windows:
        require(path.anchor != "//", "Préfixe de chemin ambigu.")
        return
    require(not path.anchor or path.is_absolute(), "Chemin relatif à un lecteur refusé.")
    require(not path.drive.startswith("\\\\"), "Chemin UNC ou périphérique refusé.")
    components = path.parts[1:] if path.anchor else path.parts
    for part in components:
        stem = part.split(".", 1)[0].rstrip(" ").upper()
        reserved = (stem in {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$", "CLOCK$"}
                    or re.fullmatch(r"(?:COM|LPT)[1-9¹²³]", stem) is not None)
        require(not reserved and not part.endswith((" ", ".")) and "~" not in part
                and not any(c in '<>:"|?*' or ord(c) < 32 or ord(c) == 127 for c in part),
                "Composant Windows ambigu ou réservé.")


def _require_destination_scope(canonical_out):
    clone = HERE.parent
    dist = clone / "dist"
    require(canonical_out.parent != canonical_out and canonical_out != clone
            and canonical_out not in clone.parents
            and (clone not in canonical_out.parents or canonical_out == dist
                 or dist in canonical_out.parents),
            "Dans le clone, choisir seulement dist ou un sous-dossier dédié.")


def publish_candidates(out, entries):
    """Preflight all known targets, then create exclusively or reuse exact bytes.

    The caller owns an ordinary, stable output directory and operates exclusively.
    No overwrite or cleanup, not a transaction and not a hostile-race defense.
    Only the final output directory and the fixed lab child may be created.
    """
    require(type(entries) is dict and frozenset(entries) in
            (R1_OUTPUTS, R2_OUTPUTS, R2_OUTPUTS | {LAB_OUTPUT}),
            "Famille de sorties inconnue.")
    require(all(type(data) is bytes and 0 < len(data) <= MAX_OUTPUT_BYTES
                for data in entries.values()), "Taille de sortie invalide.")
    require(isinstance(out, Path), "Dossier de sortie invalide.")
    _require_output_syntax(out, windows=os.name == "nt")
    out = out.absolute()
    _require_output_syntax(out, windows=os.name == "nt")
    require(out.parent != out, "Choisir un dossier de sortie distinct et ordinaire.")

    # Check every existing ancestor lexically, before reading any target.
    # Do not resolve through a symlink/junction or create arbitrary ancestors.
    dirs = {}
    for parent in reversed(out.parents):
        info = _lstat_missing(parent)
        require(_plain_stat(info, True), "Parent absent ou non ordinaire.")
        dirs[parent] = info

    allowed_dirs = [out]
    if LAB_OUTPUT in entries:
        allowed_dirs.append(out / "graphics-lab")
    missing_dirs = []
    for path in allowed_dirs:
        if path.parent in missing_dirs:
            info = None
        else:
            info = _lstat_missing(path)
        if info is None:
            missing_dirs.append(path)
        else:
            require(_plain_stat(info, True), "Dossier de sortie non ordinaire.")
            dirs[path] = info

    def guard_dirs():
        # Resolve only after the lexical no-link ancestor checks above.
        # Reject ordinary aliases as well (e.g. alternate spelling of a clone
        # directory); compare scope on the actual canonical output path.
        for path, original in dirs.items():
            _same_plain(path, original, True)
            require(path.resolve(strict=True) == path, "Alias de dossier refusé.")
        canonical_out = (out.resolve(strict=True) if out in dirs
                         else out.parent.resolve(strict=True) / out.name)
        require(canonical_out == out, "Alias de sortie refusé.")
        _require_destination_scope(canonical_out)

    # Full known-conflict preflight before any write, including the opt-in lab.
    targets = {}
    guard_dirs()
    for name, data in entries.items():
        path = out / name
        info = None if path.parent in missing_dirs else _lstat_missing(path)
        if info is not None:
            require(_plain_stat(info, False), "Fichier de sortie non ordinaire.")
            _read_identical(path, data, info)
        targets[path] = (data, info)

    # The operation is not batch-atomic. If a later I/O error occurs, preserve
    # already created files or an incomplete path for the operator to inspect.
    guard_dirs()
    for path in missing_dirs:
        require(_lstat_missing(path) is None, "Création concurrente ; conserver les fichiers.")
        path.mkdir()
        info = _lstat_missing(path)
        require(_plain_stat(info, True), "Dossier créé non ordinaire.")
        dirs[path] = info
        guard_dirs()

    result = []
    for path, (data, original) in targets.items():
        guard_dirs()
        if original is not None:
            _read_identical(path, data, original)
            result.append((path, False))
            continue
        require(_lstat_missing(path) is None, "Création concurrente ; conserver les fichiers.")
        with path.open("xb") as stream:
            require(stream.write(data) == len(data), "Écriture incomplète ; conserver le fichier.")
        info = _lstat_missing(path)
        require(_plain_stat(info, False), "Sortie créée non ordinaire.")
        _read_identical(path, data, info)
        targets[path] = (data, info)
        result.append((path, True))
    guard_dirs()
    for path, (data, info) in targets.items():
        _read_identical(path, data, info)
    return result


def publish_or_refuse(out, entries):
    try:
        for path, created in publish_candidates(out, entries):
            state = "créé" if created else "identique, conservé"
            name = path.relative_to(out.absolute()).as_posix()
            print(f"{path}  sha256={hashlib.sha256(entries[name]).hexdigest()} ({state})")
    except (OSError, ValueError):
        raise SystemExit("Sortie graphismes refusée : conserver les anciens fichiers ; "
                         "choisir un autre dossier de sortie ordinaire, parent déjà présent. "
                         "Aucune suppression ou écrasement automatique.") from None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE.parent / "dist")
    parser.add_argument("--check", action="store_true", help="validate without writing packs")
    parser.add_argument("--verify-artifacts", type=Path, help="directory with downloaded files (optional)")
    args = parser.parse_args()
    base, lock = load_inputs()
    artifacts = packs(base, lock)
    if args.verify_artifacts:
        verify_artifacts(base, lock, args.verify_artifacts)
    if not args.check:
        publish_or_refuse(args.out, {
            f"tlc-alpha-0.3.5-graphics-{profile}.mrpack": data
            for profile, data in artifacts.items()
        })
    print("Three isolated client profiles validated; Core server unchanged.")


if __name__ == "__main__":
    main()
