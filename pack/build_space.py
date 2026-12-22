"""Build the opt-in dedicated Lab Space manifest; never fetch or run mods."""
import argparse
import io
import hashlib
import json
from pathlib import Path
import re
import zipfile

from build import build, require

HERE = Path(__file__).parent
ADDONS = (
    ("create_aeronauten-0.2.0-alpha6c.jar", "CUxOFv8t", "PJMYWmPj", "required"),
    ("dimensional_sable-1.1.0.jar", "Iq9c4mLa", "qU6WVBqC", "unsupported"),
)

CORE_METADATA_SHA256="0d701f3574ab93108649bdb3ab8b9d7390e0fc8b67be30b7f37b60aca9b27e66"
SPACE_METADATA_SHA256="0e8feac0c390a686b7a840a5580dc555f751c2f9049047cc6ec94815aafc2801"

def metadata_pin(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()

def pack(base, additions):
    require(type(base) is dict and set(base)=={"formatVersion","game","versionId","name","summary","dependencies","files"},"wrong Core manifest fields")
    require(type(base["formatVersion"]) is int and base["formatVersion"]==1 and base["game"]=="minecraft","invalid format")
    build(base,"core")
    require(metadata_pin({"dependencies":base["dependencies"],"files":base["files"]})==CORE_METADATA_SHA256,"Core pin changed")
    require(metadata_pin(additions)==SPACE_METADATA_SHA256,"Lab Space metadata pin changed")
    require(len(additions) == len(ADDONS), "wrong Lab Space file count")
    for item, (name, project, version, client) in zip(additions, ADDONS):
        require(item["path"] == f"mods/{name}", "wrong file")
        require(item["env"] == {"client": client, "server": "required"}, "wrong side")
        require(item["downloads"] == [f"https://cdn.modrinth.com/data/{project}/versions/{version}/{name}"], "wrong version URL")
        require(type(item["fileSize"]) is int and item["fileSize"] > 0, "wrong file size")
        require(set(item["hashes"]) == {"sha1", "sha512"}, "wrong hash keys")
        for alg, length in (("sha1", 40), ("sha512", 128)):
            require(re.fullmatch(r"[a-f0-9]{%s}" % length, item["hashes"][alg]), "wrong hash")
    files = [*base["files"], *additions]
    require(len({item["path"] for item in files}) == 5, "duplicate path")
    index = dict(formatVersion=1,game="minecraft",dependencies=base["dependencies"],versionId="0.2.0-lab-space",
                 name="The Lost Civilization — Lab Space (Dedicated)",
                 summary="Profil alpha expérimental pour serveur dédié séparé; sans shaders.",
                 files=files)
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        member = zipfile.ZipInfo("modrinth.index.json")
        member.create_system = 3
        archive.writestr(member, json.dumps(index, sort_keys=True, indent=2) + "\n")
    output = data.getvalue()
    with zipfile.ZipFile(io.BytesIO(output)) as archive:
        require(archive.namelist() == ["modrinth.index.json"], "unexpected archive content")
        require(json.loads(archive.read("modrinth.index.json")) == index, "manifest round-trip failed")
    return output

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--out", type=Path, help="new .mrpack file")
    args = parser.parse_args()
    base = json.loads((HERE / "core.index.json").read_text(encoding="utf-8"))
    additions = json.loads((HERE / "space.index.json").read_text(encoding="utf-8"))
    result = pack(base, additions)
    files = [*base["files"], *additions]
    client = [f for f in files if f["env"]["client"] == "required"]
    server = [f for f in files if f["env"]["server"] == "required"]
    require(result == pack(base, additions), "non-reproducible archive")
    require(client == [*base["files"], additions[0]] and server == [*base["files"], *additions], "side divergence")
    if args.out:
        require(args.out.suffix == ".mrpack", "wrong output suffix")
        with args.out.open("xb") as out:
            out.write(result)
    print("Lab Space validated offline: 4 client / 5 server references, no JAR bundled.")

if __name__ == "__main__":
    main()
