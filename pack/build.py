"""Build the two reference-only lab packs; never fetch or bundle JARs."""
import argparse
import io
import json
from pathlib import Path
import re
import zipfile


def require(condition, message):
    if not condition:
        raise ValueError(message)


def build(index, tier):
    require(tier in {"create", "core"}, "unknown tier")
    require(index["formatVersion"] == 1 and index["game"] == "minecraft", "invalid Modrinth index")
    require(index["dependencies"] == {"minecraft": "1.21.1", "neoforge": "21.1.268"}, "runtime mismatch")
    files = index["files"]
    require(len(files) == 3 and len({f["path"] for f in files}) == 3, "unexpected core files")
    for f in files:
        require(re.fullmatch(r"mods/[A-Za-z0-9._+\-]+\.jar", f["path"]), "invalid jar path")
        require(f["env"] == {"client": "required", "server": "required"}, "client/server mismatch")
        require(type(f["fileSize"]) is int and f["fileSize"] > 0, "invalid file size")
        require(re.fullmatch(r"[a-f0-9]{40}", f["hashes"]["sha1"]), "invalid SHA-1")
        require(re.fullmatch(r"[a-f0-9]{128}", f["hashes"]["sha512"]), "invalid SHA-512")
        expected = r"https://cdn\.modrinth\.com/data/[A-Za-z0-9]{8}/versions/[A-Za-z0-9]{8}/"
        expected += re.escape(f["path"].split("/")[-1])
        require(len(f["downloads"]) == 1 and re.fullmatch(expected, f["downloads"][0]), "invalid download")
    if tier == "create":
        files = [f for f in files if f["path"].startswith("mods/create-1.21.1-")]
        require(len(files) == 1, "Create layer not found")
        index = dict(index, files=files, versionId="0.2.0-lab-create", name="The Lost Civilization — Lab Create")

    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        member = zipfile.ZipInfo("modrinth.index.json")
        member.create_system = 3  # Canonical ZIP metadata on Windows and Unix.
        archive.writestr(member, json.dumps(index, sort_keys=True, indent=2) + "\n")
    output = data.getvalue()
    with zipfile.ZipFile(io.BytesIO(output)) as archive:
        require(archive.namelist() == ["modrinth.index.json"], "unexpected archive content")
        require(json.loads(archive.read("modrinth.index.json")) == index, "manifest round-trip failed")
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="dist", type=Path)
    parser.add_argument("--check", action="store_true", help="validate both tiers without writing files")
    args = parser.parse_args()
    index = json.loads(Path(__file__).with_name("core.index.json").read_text(encoding="utf-8"))
    tiers = {tier: build(index, tier) for tier in ("create", "core")}
    if not args.check:
        args.out.mkdir(parents=True, exist_ok=True)
        for tier, data in tiers.items():
            (args.out / f"tlc-lab-{tier}.mrpack").write_bytes(data)
    print("Both pack indexes validated (Create: 1 file; Core: 3 files). No JAR bundled.")


if __name__ == "__main__":
    main()
