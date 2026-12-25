#!/usr/bin/env python3
"""Build a generic, optional Minecraft 1.21.1 recipe-only author pack.

Three ordinary labeled Vanilla banners; no map/world read, marker placement,
player inventory mutation, recipe grants, installation or activation.
"""
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import zipfile

NS = "tlc_expedition_markers"
# Vanilla base color, contrasting pattern color and pattern, not a proof of
# map rendering, route availability or waypoint authority.
MARKERS = (
    ("return", "blue", "white", "stripe_middle", "Retour envisagé"),
    ("review", "yellow", "black", "circle", "À revoir"),
    ("detour", "orange", "black", "stripe_downright", "Détour proposé"),
)

def canonical(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")

def component(text):
    # Exact 1.21.1 persistent item text codec expects a JSON string.
    return json.dumps({"text": text, "italic": False}, ensure_ascii=False,
                      sort_keys=True, separators=(",", ":"), allow_nan=False)

def build():
    files = {"pack.mcmeta": canonical({"pack": {"pack_format": 48,
                                                "description": "TLC — repères d'expédition facultatifs"}})}
    for key, base, contrast, pattern, label in MARKERS:
        # A full ordinary banner material bill plus two additional materials;
        # never consume a preexisting banner, named map or player's artifact.
        ingredients = ["minecraft:" + base + "_wool"] * 6 + [
            "minecraft:stick", "minecraft:paper", "minecraft:" + contrast + "_dye"]
        recipe = {
            "type": "minecraft:crafting_shapeless",
            "category": "misc",
            "ingredients": [{"item": item} for item in ingredients],
            "result": {
                "id": "minecraft:" + base + "_banner",
                "count": 1,
                "components": {
                    "minecraft:custom_name": component(label),
                    "minecraft:banner_patterns": [{"pattern": "minecraft:" + pattern,
                                                    "color": contrast}],
                },
            },
        }
        files["data/" + NS + "/recipe/" + key + ".json"] = canonical(recipe)
    output=io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_STORED) as archive:
        for name,value in sorted(files.items()):
            info=zipfile.ZipInfo(name,(1980,1,1,0,0,0))
            info.create_system=3
            info.external_attr=(0o100600<<16)
            info.compress_type=zipfile.ZIP_STORED
            archive.writestr(info,value)
    return output.getvalue()

def main():
    if len(sys.argv)!=1 or os.name!="posix":
        raise ValueError("POSIX author construction only; no arguments")
    data=build()
    os.umask(0o077)
    directory=Path(tempfile.mkdtemp(prefix="tlc-expedition-markers-author-",dir="/tmp"))
    path=directory/"tlc-expedition-marker-recipes-v0.1.zip"
    with path.open("xb") as file:
        file.write(data)
    print(f"{path} {len(data)} {hashlib.sha256(data).hexdigest()}")

if __name__=="__main__":
    try:
        main()
    except (ValueError,OSError):
        print("TLC_EXPEDITION_MARKER_AUTHOR_REFUSED",file=sys.stderr)
        raise SystemExit(2)
