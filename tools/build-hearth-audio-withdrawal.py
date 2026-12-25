#!/usr/bin/env python3
"""Build a private data-pack successor that retains the existing song key.

No install, world access, item migration, resource replacement or approval.
Only the exact historical author data zip is accepted on stdin.
"""
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import zipfile
import sys

OLD_SIZE = 1277
OLD_SHA = "3d07b48b8960c7c0accf5a7d318d835b5fde7961d083525db5ef0e0d3115d1bd"
SONG = "data/tlc_home_audio/jukebox_song/hearth.json"
RECIPE = "data/tlc_home_audio/recipe/hearth_disc.json"
META = "pack.mcmeta"

def main():
    if len(sys.argv) != 1 or os.name != "posix":
        raise ValueError("POSIX author construction only; no arguments")
    old = sys.stdin.buffer.read(OLD_SIZE + 1)
    if len(old) != OLD_SIZE or hashlib.sha256(old).hexdigest() != OLD_SHA:
        raise ValueError("exact author input required")
    with zipfile.ZipFile(io.BytesIO(old), "r") as source:
        if sorted(source.namelist()) != sorted((META, SONG, RECIPE)):
            raise ValueError("unexpected member set")
        # Reading the exact pinned archive in memory checks member CRC.
        before = {name: source.read(name) for name in (META, SONG, RECIPE)}
    metadata = (json.dumps({"pack":{"pack_format":48,
        "description":"TLC — référence sonore conservée, recette retirée"}},
        ensure_ascii=False, sort_keys=True, separators=(",",":"))+"\n").encode("utf-8")
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w",compression=zipfile.ZIP_STORED) as target:
        for name,value in sorted({META:metadata,SONG:before[SONG]}.items()):
            info=zipfile.ZipInfo(name,(1980,1,1,0,0,0))
            info.create_system=3
            info.external_attr=(0o100600<<16)
            info.compress_type=zipfile.ZIP_STORED
            target.writestr(info,value)
    data=buf.getvalue()
    os.umask(0o077)
    directory=Path(tempfile.mkdtemp(prefix="tlc-hearth-reference-author-",dir="/tmp"))
    path=directory/"tlc-hearth-sound-reference-only-v0.1.zip"
    with path.open("xb") as out:
        out.write(data)
    print(f"{path} {len(data)} {hashlib.sha256(data).hexdigest()}")

if __name__=="__main__":
    try:
        main()
    except (ValueError,OSError,zipfile.BadZipFile):
        print("TLC_HEARTH_REFERENCE_AUTHOR_REFUSED",file=sys.stderr)
        raise SystemExit(2)
