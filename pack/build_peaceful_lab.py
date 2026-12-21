"""Build the opt-in lab only; do not download or bundle mod bytes."""
import argparse
import io
import json
from pathlib import Path
import zipfile

from build import build, require

HERE = Path(__file__).parent
ADDON = {
    "path": "mods/FarmersDelight-1.21.1-1.3.4.jar",
    "hashes": {
        "sha1": "27675ddfcb8cc37e6ea1ab6c15051c7949d94657",
        "sha512": "1f6f8796469f747cff36f477b4f589a3d69613882399f9ee7f86db36c7bca9aa4828731f43db15dc6c7f5a4c1bbe3d4092a232e8cef010b09cec0581848fda90",
    },
    "env": {"client": "required", "server": "required"},
    "downloads": ["https://cdn.modrinth.com/data/R2OftAxM/versions/XTVZDOol/FarmersDelight-1.21.1-1.3.4.jar"],
    "fileSize": 3160490,
}


def pack(base):
    build(base, "core")
    require(ADDON["path"] not in {f["path"] for f in base["files"]}, "add-on already in Core")
    index = dict(base, versionId="0.2.0-lab-peaceful-food",
                 name="The Lost Civilization — Lab Cuisine",
                 summary="Essai isolé Farmer’s Delight : monde jetable uniquement.",
                 files=[*base["files"], ADDON])
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        member = zipfile.ZipInfo("modrinth.index.json")
        member.create_system = 3
        archive.writestr(member, json.dumps(index, sort_keys=True, indent=2) + "\n")
    output = buffer.getvalue()
    with zipfile.ZipFile(io.BytesIO(output)) as archive:
        require(archive.namelist() == ["modrinth.index.json"], "unexpected archive content")
        actual = json.loads(archive.read("modrinth.index.json"))
        require(actual == index, "manifest round-trip failed")
        require(all(f["env"] == {"client": "required", "server": "required"}
                    for f in actual["files"]), "client/server mismatch")
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("dist"))
    args = parser.parse_args()
    base = json.loads((HERE / "core.index.json").read_text(encoding="utf-8"))
    data = pack(base)
    require(data == pack(base), "archive not reproducible")
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "tlc-lab-peaceful-food.mrpack").write_bytes(data)
    print("Lab Cuisine: 4 client and 4 server references; no JAR bundled.")


if __name__ == "__main__":
    main()
