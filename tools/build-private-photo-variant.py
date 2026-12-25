#!/usr/bin/env python3
"""Private author texture + painting variant; NOT a photo-placement tool.

Only an explicitly selected exact PNG on stdin. No scan, filesystem input path,
network, screenshot capture, upload, recipe, entity item, random tag, installation
or mutation of world/player data. Any future distribution exposes visible pixels.
"""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import struct
import sys
import tempfile
import warnings
import zipfile
import zlib

import PIL
from PIL import Image, ImageFile

MAX_BYTES = 8 * 1024 * 1024
MAX_DIM = 4096
MAX_PIXELS = 4_000_000
MAX_CHUNKS = 4096
PNG = b"\x89PNG\r\n\x1a\n"
NAMESPACE = "tlc_photo_author"
OPAQUE = re.compile(r"photo_[0-9a-f]{16}")
DIGEST = re.compile(r"[0-9a-f]{64}")
KEEP = {b"IHDR", b"PLTE", b"tRNS", b"IDAT", b"IEND"}
APNG = {b"acTL", b"fcTL", b"fdAT"}

def require(ok):
    if not ok:
        raise ValueError("private author photo refused")

def sha(data):
    return hashlib.sha256(data).hexdigest()

def canonical(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")

def strip_ancillary(raw):
    """Check CRC and input envelope without decoding compressed metadata.
    Keep only image decoding chunks, including optional palette transparency.
    All visible pixels still require human privacy review; no anonymization.
    """
    require(type(raw) is bytes and 33 <= len(raw) <= MAX_BYTES and raw.startswith(PNG))
    pos=len(PNG)
    parts=[PNG]
    width=height=None
    seen_idat=False
    seen_end=False
    count=0
    while pos < len(raw):
        require(pos+12<=len(raw) and not seen_end)
        length,kind=struct.unpack_from(">I4s",raw,pos)
        require(re.fullmatch(rb"[A-Za-z]{4}",kind) is not None and kind not in APNG)
        end=pos+12+length
        require(end<=len(raw))
        body=raw[pos+8:end-4]
        expected=struct.unpack_from(">I",raw,end-4)[0]
        require(zlib.crc32(kind+body)&0xffffffff==expected)
        count+=1
        require(count<=MAX_CHUNKS)
        if count==1:
            require(kind==b"IHDR" and length==13)
            width,height=struct.unpack_from(">II",body)
            require(1<=width<=MAX_DIM and 1<=height<=MAX_DIM and width*height<=MAX_PIXELS)
        else:
            require(kind!=b"IHDR")
        if kind==b"IDAT":
            seen_idat=True
        if kind==b"IEND":
            require(length==0 and seen_idat and end==len(raw))
            seen_end=True
        # Unknown critical chunks are not accepted; ancillary metadata dropped.
        if kind in KEEP:
            parts.append(raw[pos:end])
        else:
            require(bool(kind[0] & 32))
        pos=end
    require(seen_end and pos==len(raw))
    return b"".join(parts),(width,height)

def to_texture(raw):
    require(PIL.__version__=="13.0.0")
    cleaned,shape=strip_ancillary(raw)
    Image.MAX_IMAGE_PIXELS=MAX_PIXELS
    ImageFile.LOAD_TRUNCATED_IMAGES=False
    with warnings.catch_warnings():
        warnings.simplefilter("error",Image.DecompressionBombWarning)
        with Image.open(io.BytesIO(cleaned),formats=("PNG",)) as checked:
            require(checked.format=="PNG" and checked.size==shape and checked.n_frames==1)
            checked.verify()
        with Image.open(io.BytesIO(cleaned),formats=("PNG",)) as loaded:
            require(loaded.size==shape and loaded.n_frames==1)
            loaded.load()
            image=loaded.convert("RGBA")
    # Place the entire image in a square. Do not crop or stretch.
    image.thumbnail((128,128),Image.Resampling.LANCZOS)
    matte=Image.new("RGB",(128,128),(34,39,42))
    matte.paste(image,((128-image.width)//2,(128-image.height)//2),image.getchannel("A"))
    texture=io.BytesIO()
    matte.save(texture,format="PNG",compress_level=9,optimize=False)
    return texture.getvalue()

def pack_bytes(entries):
    output=io.BytesIO()
    with zipfile.ZipFile(output,"w",compression=zipfile.ZIP_STORED) as archive:
        for name,value in sorted(entries.items()):
            info=zipfile.ZipInfo(name,(1980,1,1,0,0,0))
            info.create_system=3
            info.external_attr=(0o100600<<16)
            info.compress_type=zipfile.ZIP_STORED
            archive.writestr(info,value)
    return output.getvalue()

class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError("arguments refused")

def main():
    parser=Parser(description="Author-only private image material; no placement.")
    parser.add_argument("--approved-source-sha256",required=True)
    parser.add_argument("--slot",required=True,help="opaque unique photo_<16hex> never reused")
    parser.add_argument("--acknowledge-visible-to-clients",action="store_true")
    args=parser.parse_args()
    require(os.name=="posix" and DIGEST.fullmatch(args.approved_source_sha256)
            and OPAQUE.fullmatch(args.slot) and args.acknowledge_visible_to_clients)
    raw=sys.stdin.buffer.read(MAX_BYTES+1)
    require(sha(raw)==args.approved_source_sha256)
    texture=to_texture(raw)
    ident=NAMESPACE+":"+args.slot
    data=pack_bytes({
        "pack.mcmeta":canonical({"pack":{"pack_format":48,"description":"TLC — variante image auteur en attente"}}),
        "data/"+NAMESPACE+"/painting_variant/"+args.slot+".json":canonical({
            "width":1,"height":1,"asset_id":ident}),
    })
    resources=pack_bytes({
        "pack.mcmeta":canonical({"pack":{"pack_format":34,"description":"TLC — image auteur en attente"}}),
        "assets/"+NAMESPACE+"/textures/painting/"+args.slot+".png":texture,
    })
    outputs={"tlc-photo-author-data.zip":data,"tlc-photo-author-resources.zip":resources}
    metadata={"schema":1,"status":"HOLD_AUTHOR_ONLY","not_installable":True,
              "placement_guard":"required and unavailable","variant":ident,
              "source_sha256":sha(raw),"source_bytes":len(raw),"texture_sha256":sha(texture),
              "texture_bytes":len(texture),"texture_dimensions":[128,128],
              "visible_pixels":"not anonymized; owner visual approval required before any distribution",
              "files":[{"name":name,"bytes":len(content),"sha256":sha(content)}
                       for name,content in outputs.items()]}
    os.umask(0o077)
    directory=Path(tempfile.mkdtemp(prefix="tlc-private-photo-author-",dir="/tmp"))
    for name,value in (list(outputs.items())+[("MANIFEST-PRIVATE.json",canonical(metadata))]):
        with (directory/name).open("xb") as file:
            file.write(value)
    print("TLC_PHOTO_AUTHOR_BUILT not_installable=1 stage="+directory.name)

if __name__=="__main__":
    try:
        main()
    except (ValueError,OSError,RuntimeError,struct.error,Image.DecompressionBombError,
            Image.DecompressionBombWarning):
        print("TLC_PHOTO_AUTHOR_REFUSED",file=sys.stderr)
        raise SystemExit(2)
