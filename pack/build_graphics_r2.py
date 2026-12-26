"""Generate R2 client profiles and an explicitly separated unified visual lab candidate.

R1, the public alpha world and all server manifests remain immutable.
No downloads or third party binaries in the generated archives.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import tomllib
from urllib.parse import quote
import zipfile

import build_graphics as r1

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
VERSION = "0.3.5-graphics-r2"
SIDE = {"client": "required", "server": "unsupported"}
PINS = {
    # NeoForge Lamb's runtime/API/SpruceUI/Yumi are inside its official JAR.
    # Its platform-level Modrinth Fabric API dependency applies to Fabric, not NeoForge.
    "ferritecore": ("uXXizFIs", "x7kQWVju", "mods/ferritecore-7.0.3-neoforge.jar"),
    "dynamiclights": ("yBW8D80W", "bOIG2u1l", "mods/lambdynamiclights-4.8.12+1.21.1.jar"),
    "weather": ("nrikgvxm", "fUkofi3G", "mods/particlerain-4.0.5+1.21.1-neoforge.jar"),
    "lod": ("uCdwusMi", "Ez3cx7Yd", "mods/DistantHorizons-3.3.2-1.21.1-fabric-neoforge.jar"),
}
# The two dimensions-sensitive effects (weather + Better Clouds) and the LOD
# mod are absent in the unified lab; never stack on its historical Sodium 0.6.13.
PROFILES = {
    "fluide": ("fluide", ("ferritecore",)),
    "immersion": ("immersion", ("ferritecore", "dynamiclights", "weather")),
    "qualite": ("horizon", ("ferritecore", "dynamiclights", "weather")),
    "panorama": ("horizon", ("ferritecore", "dynamiclights", "weather", "lod")),
}
LAB = "unified-lab"
# Config field and enum values read from the exact artifacts. In DH 3.3.2 the
# older enableDistantGeneration boolean is obsolete; generatorPlan=DISABLED
# restricts generation to chunks actually loaded in vanilla render distance.
DH_CONFIG = '''[common.worldGenerator]
generatorPlan = "DISABLED"
chunkGeneratorMode = "PRE_EXISTING_ONLY"

[client]
threadPresetSetting = "LOW_IMPACT"

[client.advanced.graphics.quality]
lodChunkRenderDistanceRadius = 64

[client.advanced.autoUpdater]
enableAutoUpdater = false
enableSilentUpdates = false
'''


def load():
    base, first = r1.load_inputs()
    second = json.loads((HERE / "graphics-r2.lock.json").read_text(encoding="utf-8"))
    validate_lock(second)
    return base, first, second


def validate_lock(lock):
    r1.require(set(lock) == set(PINS), "R2 lock membership")
    for key, (project, version, path) in PINS.items():
        row = lock[key]
        r1.require(set(row) == {"project_id", "version_id", "version", "license", "file"}, "R2 fields")
        r1.require((row["project_id"], row["version_id"]) == (project, version), "R2 version pin")
        r1.require(bool(row["version"]) and bool(row["license"]), "artifact attribution")
        f = row["file"]
        r1.require(set(f) == {"path", "fileSize", "hashes", "env", "downloads"}, "artifact fields")
        r1.require(f["path"] == path and f["env"] == SIDE, "client-only path")
        r1.require(type(f["fileSize"]) is int and 0 < f["fileSize"] <= 32 << 20, "bounded file size")
        r1.require(set(f["hashes"]) == {"sha1", "sha512"}, "artifact hashes")
        for alg, count in (("sha1", 40), ("sha512", 128)):
            r1.require(re.fullmatch(r"[a-f0-9]{%s}" % count, f["hashes"][alg]), "hash format")
        url = f"https://cdn.modrinth.com/data/{project}/versions/{version}/{quote(path.split('/')[-1])}"
        r1.require(f["downloads"] == [url], "canonical official CDN URL")


def union_server():
    # Reuse the repository's exact audited nine-JAR server reference, not a
    # historical player delivery or mutable live world.
    sys.path.insert(0, str(ROOT / "lab/playable/unified/native"))
    from union_profile import profile
    server, old = profile(ROOT)
    r1.require(len(server) == 9 and old["path"] == "mods/sodium-neoforge-0.6.13+mc1.21.1.jar",
               "unified server identity")
    return [server[p] for p in sorted(server)]


def index_for(base, first, second, profile):
    validate_lock(second)
    r1.validate_lock(first)
    if profile == LAB:
        common = r1.index_for(base, first, "immersion")
        server = union_server()
        r1.require(all(f in server for f in base["files"]), "unified Core parity")
        files = [*server, *common["files"][3:], second["ferritecore"]["file"], second["dynamiclights"]["file"]]
        index = {**common, "versionId": "tlc-unified-graphics-r2-lab",
                 "name": "TLC Unified - Graphismes R2 LAB UNIQUEMENT",
                 "summary": "Candidat de laboratoire distinct; pas le serveur alpha ni release joueur.",
                 "files": files}
    else:
        r1.require(profile in PROFILES, "unknown R2 profile")
        base_name, additions = PROFILES[profile]
        common = r1.index_for(base, first, base_name)
        server = base["files"]
        files = [*common["files"], *(second[k]["file"] for k in additions)]
        index = {**common, "versionId": f"{VERSION}-{profile}",
                 "name": f"TLC Alpha 0.3.5 - Graphismes R2 {profile.capitalize()} (candidat)",
                 "summary": "Client uniquement; Core identique; sans shader; nouveau profil Prism.",
                 "files": files}
    r1.require(len(files) == len({f["path"] for f in files}), "duplicate path")
    r1.require([f for f in files if f["env"]["server"] != "unsupported"] == server, "server parity")
    r1.require(all("sodium-neoforge-0.6" not in f["path"] for f in files), "old Sodium forbidden")
    return index


def client_overrides(profile):
    if profile == LAB:
        first_profile, additions = "immersion", ("ferritecore", "dynamiclights")
    else:
        r1.require(profile in PROFILES, "unknown R2 profile")
        first_profile, additions = PROFILES[profile]
    out = {"client-overrides/options.txt": r1.options_for(first_profile)}
    if "dynamiclights" in additions:
        mode = "fancy" if profile in ("qualite", "panorama") else "fast"
        out["client-overrides/config/lambdynlights.toml"] = (
            f'mode = "{mode}"\nchunk_rebuild_scheduler = "culling"\n'
            "[light_sources]\nself = true\nentities = true\nwater_sensitive_check = true\n"
        )
    if "lod" in additions:
        out["client-overrides/config/DistantHorizons.toml"] = DH_CONFIG
    return out


def pack_bytes(index, profile):
    buf = io.BytesIO()
    overrides = client_overrides(profile)
    if "client-overrides/config/DistantHorizons.toml" in overrides:
        dh = tomllib.loads(overrides["client-overrides/config/DistantHorizons.toml"])
        r1.require(dh["common"]["worldGenerator"]["generatorPlan"] == "DISABLED"
                   and dh["common"]["worldGenerator"]["chunkGeneratorMode"] == "PRE_EXISTING_ONLY"
                   and dh["client"]["advanced"]["autoUpdater"]["enableAutoUpdater"] is False
                   and dh["client"]["advanced"]["autoUpdater"]["enableSilentUpdates"] is False,
                   "no distant generation or auto updates")
    entries = {"modrinth.index.json": json.dumps(index, sort_keys=True, indent=2) + "\n", **overrides}
    with zipfile.ZipFile(buf, "w") as archive:
        for path, data in entries.items():
            member = zipfile.ZipInfo(path)
            member.create_system = 3
            archive.writestr(member, data)
    data = buf.getvalue()
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        r1.require(archive.namelist() == list(entries), "unexpected archive members")
        r1.require(all(archive.read(k) == v.encode() for k, v in entries.items()), "archive round trip")
    return data


def archives(base, first, second, *, include_lab=False):
    profiles = [*PROFILES, *([LAB] if include_lab else [])]
    return {p: pack_bytes(index_for(base, first, second, p), p) for p in profiles}


def verify_artifacts(index, directories):
    for entry in index["files"]:
        name = entry["path"].split("/")[-1]
        paths = [d / name for d in directories if (d / name).is_file() and not (d / name).is_symlink()]
        r1.require(len(paths) == 1, f"exactly one artifact required: {name}")
        path = paths[0]
        r1.require(path.stat().st_size == entry["fileSize"], f"size mismatch: {name}")
        raw = path.read_bytes()
        for alg, digest in entry["hashes"].items():
            r1.require(hashlib.new(alg, raw).hexdigest() == digest, f"hash mismatch: {name}")
    print(f"{len(index['files'])} artifact sizes and both hashes verified.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=ROOT / "dist", type=Path)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--include-unified-lab", action="store_true",
                        help="also build a distinct non-player lab archive")
    parser.add_argument("--verify-artifacts", type=Path, action="append", default=[])
    args = parser.parse_args(argv)
    base, first, second = load()
    result = archives(base, first, second, include_lab=args.include_unified_lab)
    r1.require(result == archives(base, first, second, include_lab=args.include_unified_lab), "reproducibility")
    if args.verify_artifacts:
        verify_artifacts(index_for(base, first, second, "panorama"), args.verify_artifacts)
        if args.include_unified_lab:
            verify_artifacts(index_for(base, first, second, LAB), args.verify_artifacts)
    if not args.check:
        for profile, data in result.items():
            path = (args.out / "graphics-lab" / "tlc-unified-graphics-r2-lab.mrpack") if profile == LAB else (
                args.out / f"tlc-alpha-0.3.5-graphics-r2-{profile}.mrpack")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            print(f"{path}  sha256={hashlib.sha256(data).hexdigest()}")
    print(f"{len(result)} candidate packs validated; no changes to any game world/server.")


if __name__ == "__main__":
    main()
