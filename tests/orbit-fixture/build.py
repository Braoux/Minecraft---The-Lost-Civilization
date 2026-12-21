"""Validate and package an opt-in Minecraft 1.21.1 dimension fixture."""
import argparse
import io
import json
from pathlib import Path
import zipfile


HERE = Path(__file__).parent
DIMENSION = "data/tlc_orbit_lab/dimension/fixture.json"
NAMES = {"pack.mcmeta", DIMENSION}


def unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate JSON key: {key}")
        out[key] = value
    return out


def parse(data):
    return json.loads(data, object_pairs_hook=unique)


def validate(files):
    if set(files) != NAMES:
        raise ValueError("fixture must contain exactly pack.mcmeta and one private-namespace dimension")
    pack = parse(files["pack.mcmeta"])
    if set(pack) != {"pack"} or set(pack["pack"]) != {"pack_format", "description"} or type(pack["pack"]["pack_format"]) is not int or pack["pack"]["pack_format"] != 48 or not isinstance(pack["pack"]["description"], str):
        raise ValueError("invalid format-48 pack metadata")
    dimension = parse(files[DIMENSION])
    expect = {"type": "minecraft:the_end", "generator": {"type": "minecraft:flat", "settings": {
        "biome": "minecraft:the_void", "features": False, "lakes": False,
        "layers": [{"block": "minecraft:bedrock", "height": 1},
                   {"block": "minecraft:smooth_stone", "height": 1}],
        "structure_overrides": [],
    }}}
    if dimension != expect or any(type(layer["height"]) is not int for layer in dimension["generator"]["settings"]["layers"]) or type(dimension["generator"]["settings"]["features"]) is not bool or type(dimension["generator"]["settings"]["lakes"]) is not bool:
        raise ValueError("unexpected dimension or generator settings: not the inert fixture")
    return pack, dimension


def build(files):
    validate(files)
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        for name in sorted(files):
            canonical = json.dumps(parse(files[name]), ensure_ascii=False, sort_keys=True, indent=2) + "\n"
            archive.writestr(zipfile.ZipInfo(name), canonical.encode())
    data = output.getvalue()
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        actual = archive.namelist()
        if actual != sorted(NAMES) or archive.testzip() is not None:
            raise ValueError("invalid archive")
        validate({name: archive.read(name) for name in actual})
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="write the archive at the chosen path; default is check only")
    opt = parser.parse_args()
    source = HERE / "datapack"
    files = {path.relative_to(source).as_posix(): path.read_bytes()
             for path in source.rglob("*") if path.is_file()}
    data = build(files)
    if opt.out:
        opt.out.parent.mkdir(parents=True, exist_ok=True)
        opt.out.write_bytes(data)
    print("Format 48 and exact namespace allowlist verified. No vanilla resources, functions or tags. No game run.")


if __name__ == "__main__":
    main()
