"""Generate isolated client-only TLC graphics candidates for Prism, without touching alpha worlds."""
import argparse
import hashlib
import io
import json
from pathlib import Path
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
        args.out.mkdir(parents=True, exist_ok=True)
        for profile, data in artifacts.items():
            path = args.out / f"tlc-alpha-0.3.5-graphics-{profile}.mrpack"
            path.write_bytes(data)
            print(f"{path}  sha256={hashlib.sha256(data).hexdigest()}")
    print("Three isolated client profiles validated; Core server unchanged.")


if __name__ == "__main__":
    main()
