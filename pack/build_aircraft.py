"""Build the additive TLC alpha airplane candidate; no JARs or world are bundled."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import zipfile

from build import build, require

ROOT = Path(__file__).resolve().parents[1]
NAME = "tlc-alpha-0.3.5-aircraft-r1.mrpack"
AIR = {
    "path": "mods/immersive_aircraft-neoforge-1.7.0+1.21.1.jar",
    "hashes": {
        "sha1": "5cf33cd634a88ec5728668bf13421645f11fbbe4",
        "sha512": "a5dbd47dc22aaaeb7bc0151af98ae8b1c53b41e6fb14ada56586dc721142e51f95a681dff146f2f93df011e63ef74e6cc475be20124713ff2c4134cd2ce66294",
    },
    "env": {"client": "required", "server": "required"},
    "downloads": ["https://cdn.modrinth.com/data/x3HZvrj6/versions/xO17G766/immersive_aircraft-neoforge-1.7.0%2B1.21.1.jar"],
    "fileSize": 2543237,
}


def load_inputs(root=ROOT):
    def read(path):
        return json.loads((root / path).read_text(encoding="utf-8"))
    return (read("pack/core.index.json"),
            read("tests/civilair-player-release/modrinth.index.json"),
            read("lab/playable/civilair/CIVILAIR-INPUTS.json"))


def pack_bytes(core, civil, lock):
    build(core, "core")  # validates the unchanged original manifest
    require(civil["dependencies"] == core["dependencies"] and
            civil["game"] == "minecraft" and civil["formatVersion"] == 1,
            "civil runtime mismatch")
    require(civil["files"] == [AIR], "civil aircraft pin differs")
    artifact = lock["runtime"]["core_artifacts"][AIR["path"].split("/")[-1]]
    require(artifact["bytes"] == AIR["fileSize"] and
            all(artifact[k] == AIR["hashes"][k] for k in ("sha1", "sha512")),
            "civil laboratory lock differs")
    files = [*core["files"], AIR]
    require(len({f["path"].casefold() for f in files}) == 4, "duplicate path")
    index = dict(core, files=files, versionId="0.3.5-aircraft-r1",
                 name="TLC Alpha 0.3.5 — Aircraft R1 (candidat)",
                 summary="Core intact + Immersive Aircraft 1.7.0; copie de test uniquement.")
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        member = zipfile.ZipInfo("modrinth.index.json")
        member.create_system = 3
        archive.writestr(member, json.dumps(index, sort_keys=True, indent=2) + "\n")
    output = data.getvalue()
    with zipfile.ZipFile(io.BytesIO(output)) as archive:
        require(archive.namelist() == ["modrinth.index.json"] and
                json.loads(archive.read("modrinth.index.json")) == index, "manifest round-trip")
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "dist")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = pack_bytes(*load_inputs())
    require(data == pack_bytes(*load_inputs()), "non-reproducible pack")
    if not args.check:
        args.out.mkdir(parents=True, exist_ok=True)
        path = args.out / NAME
        if path.exists():
            require(path.read_bytes() == data, "existing output differs; not overwritten")
        else:
            with path.open("xb") as f:
                f.write(data)
        print(path)
    print("4 mods, client/server parity; SHA256=" + hashlib.sha256(data).hexdigest())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
