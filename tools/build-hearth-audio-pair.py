#!/usr/bin/env python3
"""Build the exact optional TLC hearth sound author pair; never install it."""

import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import zipfile

OGG_BYTES = 151931
OGG_SHA256 = "099936ffc8b8570343357a83c547d9840551c7189170d47cc22dc4250b4d0359"
NS = "tlc_home_audio"
EVENT = NS + ":hearth"

def canonical(data):
    return (json.dumps(data, ensure_ascii=False, sort_keys=True,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")

def component(text):
    return json.dumps({"text": text, "italic": False}, ensure_ascii=False,
                      separators=(",", ":"))

def pack_bytes(entries):
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, value in sorted(entries.items()):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (0o100600 << 16)
            info.compress_type = zipfile.ZIP_STORED
            archive.writestr(info, value)
    return output.getvalue()

def materialize(ogg):
    if (type(ogg) is not bytes or len(ogg) != OGG_BYTES
            or hashlib.sha256(ogg).hexdigest() != OGG_SHA256
            or not ogg.startswith(b"OggS")):
        raise ValueError("exact author audio required")

    data = {
        "pack.mcmeta": canonical({"pack": {"pack_format": 48,
                                         "description": "TLC — pastille sonore facultative"}}),
        "data/" + NS + "/jukebox_song/hearth.json": canonical({
            # Direct holder; do not assume the namespaced event is in the
            # builtin sound event registry. Distance is a candidate parameter,
            # not evidence of audibility or of actual client attenuation.
            "sound_event": {"sound_id": EVENT, "range": 12.0},
            "description": {"text": "Retour au foyer"},
            "length_in_seconds": 32.0,
            "comparator_output": 0,
        }),
        "data/" + NS + "/recipe/hearth_disc.json": canonical({
            "type": "minecraft:crafting_shapeless",
            "category": "misc",
            "ingredients": [{"item": item} for item in
                            ("minecraft:flint", "minecraft:amethyst_shard", "minecraft:copper_ingot")],
            "result": {
                # Use a commonplace base item, not an obtainable rare Vanilla disc.
                "id": "minecraft:flint",
                "count": 1,
                "components": {
                    "minecraft:max_stack_size": 1,
                    "minecraft:custom_name": component("Pastille sonore du foyer"),
                    "minecraft:lore": [component("À écouter au jukebox, si tu le souhaites."),
                                       component("Ne pas utiliser comme silex ordinaire.")],
                    "minecraft:jukebox_playable": {"song": EVENT, "show_in_tooltip": True},
                }
            },
        }),
    }
    resources = {
        "pack.mcmeta": canonical({"pack": {"pack_format": 34,
                                         "description": "TLC — son original facultatif"}}),
        "assets/" + NS + "/sounds.json": canonical({
            "hearth": {"subtitle": "subtitles.tlc_home_audio.hearth",
                       "sounds": [{"name": EVENT, "stream": True,
                                   "attenuation_distance": 12}]}
        }),
        "assets/" + NS + "/lang/fr_fr.json": canonical({
            "subtitles.tlc_home_audio.hearth": "Musique du foyer"}),
        "assets/" + NS + "/lang/en_us.json": canonical({
            "subtitles.tlc_home_audio.hearth": "Hearth music"}),
        "assets/" + NS + "/sounds/hearth.ogg": ogg,
    }
    return {
        "tlc-hearth-sound-data-v0.1.zip": pack_bytes(data),
        "tlc-hearth-sound-resources-v0.1.zip": pack_bytes(resources),
    }

def main():
    if len(sys.argv) != 1 or os.name != "posix":
        raise ValueError("POSIX author construction only; no arguments")
    ogg = sys.stdin.buffer.read(OGG_BYTES + 1)
    outputs = materialize(ogg)
    os.umask(0o077)
    directory = Path(tempfile.mkdtemp(prefix="tlc-hearth-sound-author-", dir="/tmp"))
    for name, contents in outputs.items():
        with (directory / name).open("xb") as file:
            file.write(contents)
        print(f"{name} {len(contents)} {hashlib.sha256(contents).hexdigest()}")
    print(f"Author outputs: {directory}")

if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError):
        print("TLC_HEARTH_AUTHOR_BUILD_REFUSED", file=sys.stderr)
        raise SystemExit(2)
