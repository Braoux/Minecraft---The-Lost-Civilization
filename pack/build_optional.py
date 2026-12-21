"""Build two isolated, reference-only experiments, never download or run mods."""
import argparse
import io
import json
from pathlib import Path
import re
from urllib.parse import quote
import zipfile

from build import build, require

HERE = Path(__file__).parent
LAYERS = {
    "deep-seas": ("mods/create_submarine-", "required"),
    "sodium": ("mods/sodium-neoforge-", "unsupported"),
}


def pack(base, add, layer):
    build(base, "core")  # Reuse the production core index validator without modifying it.
    prefix, server = LAYERS[layer]
    path = add["path"]
    require(path.startswith(prefix) and re.fullmatch(r"mods/[A-Za-z0-9._+\-]+\.jar", path), "bad override path")
    require(path not in {f["path"] for f in base["files"]}, "duplicate path")
    require(add["env"] == {"client": "required", "server": server}, "wrong profile side")
    require(type(add["fileSize"]) is int and add["fileSize"] > 0, "missing size")
    for algo, length in (("sha1", 40), ("sha512", 128)):
        require(re.fullmatch(r"[a-f0-9]{%s}" % length, add["hashes"][algo]), "wrong hash format")
    template = r"https://cdn\.modrinth\.com/data/[A-Za-z0-9]{8}/versions/[A-Za-z0-9]{8}/"
    require(len(add["downloads"]) == 1 and re.fullmatch(template + re.escape(quote(path.split("/")[-1])), add["downloads"][0]), "invalid download")
    index = dict(base, versionId="0.2.0-lab-" + layer,
                 name="The Lost Civilization — Lab " + layer,
                 files=[*base["files"], add])
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        member = zipfile.ZipInfo("modrinth.index.json")
        member.create_system = 3  # Match canonical Core ZIP metadata.
        archive.writestr(member,
                         json.dumps(index, sort_keys=True, indent=2) + "\n")
    return data.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=Path("dist"), type=Path)
    opt = parser.parse_args()
    base = json.loads((HERE / "core.index.json").read_text(encoding="utf-8"))
    adds = json.loads((HERE / "optional.index.json").read_text(encoding="utf-8"))
    require(set(adds) == set(LAYERS), "unknown or missing profiles")
    for layer, addition in adds.items():
        data = pack(base, addition, layer)
        require(data == pack(base, addition, layer), "non-reproducible archive")
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            require(archive.namelist() == ["modrinth.index.json"], "unexpected archive content")
            index = json.loads(archive.read("modrinth.index.json"))
        server_files = [f for f in index["files"] if f["env"]["server"] == "required"]
        expected = [*base["files"], addition] if layer == "deep-seas" else base["files"]
        require(server_files == expected and index["files"] == [*base["files"], addition], "side divergence")
        opt.out.mkdir(parents=True, exist_ok=True)
        (opt.out / f"tlc-lab-{layer}.mrpack").write_bytes(data)
        print(f"{layer}: {len(index['files'])} client references, {len(server_files)} server references")


if __name__ == "__main__":
    main()
