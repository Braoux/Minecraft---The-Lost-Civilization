#!/usr/bin/env python3
"""Build a private resource-only pack from the two exact original author cues.

Input: concatenated open then close OGG bytes on stdin. No sound playback,
microphone, capture, network, player routing, world or profile modification.
"""
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import zipfile
import sys

NS="tlc_radio_cues"
OPEN=(4682,"cc16e4a046c389e3c32e4fff2b438e3d2d7a839b7e71071e5dac547c16d80f36")
CLOSE=(5385,"2934274df34125cf84244ec843794eac95ac97e7676cf63308fc96eaee078f4e")

def canonical(value):
    return (json.dumps(value,ensure_ascii=False,sort_keys=True,
                       separators=(",",":"),allow_nan=False)+"\n").encode("utf-8")

def pinned(value,pin):
    if (len(value)!=pin[0] or hashlib.sha256(value).hexdigest()!=pin[1]
            or not value.startswith(b"OggS")):
        raise ValueError("exact author cue required")
    return value

def main():
    if len(sys.argv)!=1 or os.name!="posix":
        raise ValueError("POSIX author construction only; no arguments")
    raw=sys.stdin.buffer.read(OPEN[0]+CLOSE[0]+1)
    if len(raw)!=OPEN[0]+CLOSE[0]:
        raise ValueError("exact author input length required")
    cue_open=pinned(raw[:OPEN[0]],OPEN)
    cue_close=pinned(raw[OPEN[0]:],CLOSE)
    files={
        "pack.mcmeta":canonical({"pack":{"pack_format":34,"description":"TLC — contacts radio auteur facultatifs"}}),
        "assets/"+NS+"/sounds.json":canonical({
            "contact_open":{"subtitle":"subtitles.tlc_radio_cues.open",
                            "sounds":[{"name":NS+":radio_open","stream":False}]},
            "contact_close":{"subtitle":"subtitles.tlc_radio_cues.close",
                             "sounds":[{"name":NS+":radio_close","stream":False}]}}),
        "assets/"+NS+"/lang/fr_fr.json":canonical({
            "subtitles.tlc_radio_cues.open":"Bruit de contact radio",
            "subtitles.tlc_radio_cues.close":"Fin du bruit de contact radio"}),
        "assets/"+NS+"/lang/en_us.json":canonical({
            "subtitles.tlc_radio_cues.open":"Radio contact sound",
            "subtitles.tlc_radio_cues.close":"End of radio contact sound"}),
        "assets/"+NS+"/sounds/radio_open.ogg":cue_open,
        "assets/"+NS+"/sounds/radio_close.ogg":cue_close,
    }
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w",compression=zipfile.ZIP_STORED) as archive:
        for name,value in sorted(files.items()):
            info=zipfile.ZipInfo(name,(1980,1,1,0,0,0))
            info.create_system=3
            info.external_attr=(0o100600<<16)
            info.compress_type=zipfile.ZIP_STORED
            archive.writestr(info,value)
    data=out.getvalue()
    os.umask(0o077)
    directory=Path(tempfile.mkdtemp(prefix="tlc-radio-cue-resource-author-",dir="/tmp"))
    path=directory/"tlc-radio-contact-resources-v0.1.zip"
    with path.open("xb") as file:
        file.write(data)
    print(f"{path} {len(data)} {hashlib.sha256(data).hexdigest()}")
if __name__=="__main__":
    try:
        main()
    except (ValueError,OSError):
        print("TLC_RADIO_CUE_RESOURCE_AUTHOR_REFUSED",file=sys.stderr)
        raise SystemExit(2)
