"""Write a tiny, original Minecraft structure template with a deterministic gzip header."""
import base64
import gzip
import hashlib
from pathlib import Path
import struct
import sys

def utf(s):
    b = s.encode("utf-8")
    return struct.pack(">H", len(b)) + b

def tag(kind, name, data):
    return bytes([kind]) + utf(name) + data

def i(value):
    return struct.pack(">i", value)

def seq(kind, entries):
    return bytes([kind]) + i(len(entries)) + b"".join(entries)

def block(x, state):
    return tag(9, "pos", seq(3, [i(x), i(0), i(0)])) + tag(3, "state", i(state)) + b"\0"

payload = tag(10, "", b"".join([
    tag(3, "DataVersion", i(3955)),
    tag(9, "size", seq(3, [i(3), i(1), i(1)])),
    tag(9, "palette", seq(10, [tag(8, "Name", utf(id_)) + b"\0"
                                for id_ in ("minecraft:stone", "minecraft:air")])),
    tag(9, "blocks", seq(10, [block(0, 0), block(1, 1), block(2, 1)])),
    tag(9, "entities", seq(10, [])),
]) + b"\0")

if __name__ == "__main__":
    path = Path(sys.argv[1]) / "data/tlc_gametest/structure/placement_pad.nbt"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(payload, mtime=0))

    tire_path = path.with_name("tire_probe_pad.nbt")
    if "--tire-probe" in sys.argv[2:]:
        def tire_block(x, y, z):
            return tag(9, "pos", seq(3, [i(x), i(y), i(z)])) + tag(3, "state", i(int(y != 0))) + b"\0"
        tire_payload = tag(10, "", b"".join([
            tag(3, "DataVersion", i(3955)),
            tag(9, "size", seq(3, [i(5), i(3), i(5)])),
            tag(9, "palette", seq(10, [tag(8, "Name", utf(block_id)) + b"\0"
                                      for block_id in ("minecraft:stone", "minecraft:air")])),
            tag(9, "blocks", seq(10, [tire_block(x, y, z)
                                    for y in range(3) for z in range(5) for x in range(5)])),
            tag(9, "entities", seq(10, [])),
        ]) + b"\0")
        tire_path.write_bytes(gzip.compress(tire_payload, mtime=0))
    else:
        tire_path.unlink(missing_ok=True)

    traction_path = path.with_name("traction_probe_pad.nbt")
    if "--traction-probe" in sys.argv[2:]:
        # Two identical pads, 7 air blocks apart; no entities or world data.
        def traction_block(x, y, z):
            floor = y == 0 and (x < 15 or x >= 22)
            return tag(9, "pos", seq(3, [i(x), i(y), i(z)])) + tag(3, "state", i(int(not floor))) + b"\0"
        traction_payload = tag(10, "", b"".join([
            tag(3, "DataVersion", i(3955)),
            tag(9, "size", seq(3, [i(37), i(4), i(15)])),
            tag(9, "palette", seq(10, [tag(8, "Name", utf(block_id)) + b"\0"
                                      for block_id in ("minecraft:stone", "minecraft:air")])),
            tag(9, "blocks", seq(10, [traction_block(x, y, z)
                                    for y in range(4) for z in range(15) for x in range(37)])),
            tag(9, "entities", seq(10, [])),
        ]) + b"\0")
        traction_path.write_bytes(gzip.compress(traction_payload, mtime=0))
    else:
        traction_path.unlink(missing_ok=True)

    reconstruction_path = path.with_name("reconstruction_probe_pad.nbt")
    if "--reconstruction-probe" in sys.argv[2:]:
        def reconstruction_block(x, y, z):
            return tag(9, "pos", seq(3, [i(x), i(y), i(z)])) + tag(3, "state", i(int(y != 0))) + b"\0"
        reconstruction_payload = tag(10, "", b"".join([
            tag(3, "DataVersion", i(3955)),
            tag(9, "size", seq(3, [i(5), i(3), i(3)])),
            tag(9, "palette", seq(10, [tag(8, "Name", utf(block_id)) + b"\0"
                                       for block_id in ("minecraft:stone", "minecraft:air")])),
            tag(9, "blocks", seq(10, [reconstruction_block(x, y, z)
                                    for y in range(3) for z in range(3) for x in range(5)])),
            tag(9, "entities", seq(10, [])),
        ]) + b"\0")
        reconstruction_path.write_bytes(gzip.compress(reconstruction_payload, mtime=0))
    else:
        reconstruction_path.unlink(missing_ok=True)

    observation_path = path.with_name("material_observation_probe_pad.nbt")
    if "--material-observation-probe" in sys.argv[2:]:
        def observation_block(x, y, z):
            state = (0 if y == 0 else
                     2 if (x,y,z) == (8,1,1) else
                     3 if (x,y,z) == (8,1,5) else
                     4 if (x,y,z) == (7,1,3) else 1)
            return tag(9, "pos", seq(3, [i(x), i(y), i(z)])) + tag(3, "state", i(state)) + b"\0"
        observation_payload = tag(10, "", b"".join([
            tag(3, "DataVersion", i(3955)),
            tag(9, "size", seq(3, [i(11), i(4), i(7)])),
            tag(9, "palette", seq(10, [tag(8, "Name", utf(block_id)) + b"\0"
                for block_id in ("minecraft:stone", "minecraft:air", "minecraft:white_wool",
                                 "minecraft:black_wool", "minecraft:bricks")])),
            tag(9, "blocks", seq(10, [observation_block(x, y, z)
                                    for y in range(4) for z in range(7) for x in range(11)])),
            tag(9, "entities", seq(10, [])),
        ]) + b"\0")
        observation_path.write_bytes(gzip.compress(observation_payload, mtime=0))
    else:
        observation_path.unlink(missing_ok=True)

    four_post_path = path.with_name("four_post_practice_pad.nbt")
    if "--four-post-practice" in sys.argv[2:]:
        def palette_row(name, properties=None):
            data = tag(8, "Name", utf(name))
            if properties:
                data += tag(10, "Properties",
                            b"".join(tag(8,k,utf(v)) for k,v in sorted(properties.items())) + b"\0")
            return data + b"\0"

        elements = {(5,1,1):2,(5,1,4):3,(5,1,5):0,(9,1,0):4,(9,1,6):5,
                    (9,1,4):6,(0,1,8):7,(2,1,8):7,(4,1,8):7}
        def practice_block(x,y,z):
            state = 0 if y == 0 else elements.get((x,y,z),1)
            return tag(9,"pos",seq(3,[i(x),i(y),i(z)])) + tag(3,"state",i(state)) + b"\0"

        palette = [
            palette_row("minecraft:stone"), palette_row("minecraft:air"),
            palette_row("minecraft:lever", {"face":"floor","facing":"north","powered":"false"}),
            palette_row("minecraft:sticky_piston", {"facing":"south","extended":"false"}),
            palette_row("minecraft:white_wool"), palette_row("minecraft:black_wool"),
            palette_row("minecraft:bricks"), palette_row("minecraft:barrel",{"facing":"north","open":"false"}),
        ]
        practice_payload = tag(10,"",b"".join([
            tag(3,"DataVersion",i(3955)),tag(9,"size",seq(3,[i(11),i(4),i(9)])),
            tag(9,"palette",seq(10,palette)),
            tag(9,"blocks",seq(10,[practice_block(x,y,z) for y in range(4) for z in range(9) for x in range(11)])),
            tag(9,"entities",seq(10,[])),
        ]) + b"\0")
        four_post_path.write_bytes(gzip.compress(practice_payload,mtime=0))
    else:
        four_post_path.unlink(missing_ok=True)

    # #289: reuse the exact reviewed public laboratory NBT, never a private save.
    ground289_path = path.with_name("ground289_diagnostic_pad.nbt")
    if "--ground289-probe" in sys.argv[2:]:
        reviewed = Path(__file__).resolve().parents[2] / "lab/playable/candidates/ground289/ground289_diagnostic_pad.nbt"
        if not reviewed.is_file() or reviewed.is_symlink() or reviewed.stat().st_size != 9855:
            raise ValueError("ground289 fixture missing or unexpected size")
        raw = reviewed.read_bytes()
        if hashlib.sha256(raw).hexdigest() != "f8cb41f205a07a04b13804cb89e7ff703c00f24c42beba97c0fe492d7e01ad78":
            raise ValueError("ground289 fixture hash mismatch")
        ground289_path.write_bytes(raw)
    else:
        ground289_path.unlink(missing_ok=True)

    rail290 = path.with_name("rail290_pad.nbt")
    if "--rail290-probe" in sys.argv[2:]:
        def rail290_block(x, y, z):
            return tag(9, "pos", seq(3, [i(x), i(y), i(z)])) + tag(3, "state", i(int(y != 0))) + b"\0"
        rail290_payload = tag(10, "", b"".join([
            tag(3, "DataVersion", i(3955)),
            tag(9, "size", seq(3, [i(27), i(4), i(11)])),
            tag(9, "palette", seq(10, [tag(8, "Name", utf(block_id)) + b"\0"
                                      for block_id in ("minecraft:stone", "minecraft:air")])),
            tag(9, "blocks", seq(10, [rail290_block(x, y, z)
                                    for y in range(4) for z in range(11) for x in range(27)])),
            tag(9, "entities", seq(10, [])),
        ]) + b"\0")
        rail290.write_bytes(gzip.compress(rail290_payload, mtime=0))
    else:
        rail290.unlink(missing_ok=True)

    naval294 = path.with_name("naval294_empty_pad.nbt")
    clearance294 = path.with_name("naval294_clearance_pad.nbt")
    naval_mode = "--naval294-probe" in sys.argv[2:]
    clearance_mode = "--naval294-clearance-probe" in sys.argv[2:]
    if naval_mode and clearance_mode:
        raise ValueError("Naval294 probes must be separate")
    naval294_rle = Path(sys.argv[1]) / "tlc294/naval-basin-v0.1-fixture-rle.json"
    if naval_mode or clearance_mode:
        reviewed = Path(__file__).resolve().parents[2] / "lab/playable/candidates/naval294/naval-basin-v0.1-fixture-rle.json"
        if not reviewed.is_file() or reviewed.is_symlink() or reviewed.stat().st_size != 49984:
            raise ValueError("naval294 fixture missing or unexpected size")
        raw = reviewed.read_bytes()
        if hashlib.sha256(raw).hexdigest() != "fd59077972baf33f92255672dd3344219712a158f7d8afe26d3a7842ee92433f":
            raise ValueError("naval294 fixture hash mismatch")
        def naval294_air(x,y,z):
            return tag(9,"pos",seq(3,[i(x),i(y),i(z)])) + tag(3,"state",i(0)) + b"\0"
        data = tag(10,"",b"".join([
            tag(3,"DataVersion",i(3955)),
            tag(9,"size",seq(3,[i(37),i(14),i(45)])),
            tag(9,"palette",seq(10,[tag(8,"Name",utf("minecraft:air"))+b"\0"])),
            tag(9,"blocks",seq(10,[naval294_air(x,y,z) for y in range(14) for z in range(45) for x in range(37)])),
            tag(9,"entities",seq(10,[])),
        ])+b"\0")
        target = naval294 if naval_mode else clearance294
        other = clearance294 if naval_mode else naval294
        other.unlink(missing_ok=True)
        target.write_bytes(gzip.compress(data,mtime=0))
        naval294_rle.parent.mkdir(parents=True,exist_ok=True)
        naval294_rle.write_bytes(raw)
    else:
        naval294.unlink(missing_ok=True)
        clearance294.unlink(missing_ok=True)
        naval294_rle.unlink(missing_ok=True)

    ground289_balanced_path = path.with_name("ground289_balanced_pad.nbt")
    if "--ground289-balanced-probe" in sys.argv[2:]:
        reviewed = Path(__file__).resolve().parents[2] / "lab/playable/candidates/ground289/ground289_diagnostic_pad.nbt"
        if not reviewed.is_file() or reviewed.is_symlink() or reviewed.stat().st_size != 9855:
            raise ValueError("ground289 balanced fixture missing or unexpected size")
        raw = reviewed.read_bytes()
        if hashlib.sha256(raw).hexdigest() != "f8cb41f205a07a04b13804cb89e7ff703c00f24c42beba97c0fe492d7e01ad78":
            raise ValueError("ground289 balanced fixture hash mismatch")
        ground289_balanced_path.write_bytes(raw)
    else:
        ground289_balanced_path.unlink(missing_ok=True)

 
    # #407: own original floor-only diagnostic structure, no world or mod assets.
    air407 = path.with_name("air407_reference_pad.nbt")
    if "--air407-probe" in sys.argv[2:]:
        reviewed = Path(__file__).resolve().parents[2] / "lab/playable/candidates/air407/air407_reference_pad.nbt.base64"
        if not reviewed.is_file() or reviewed.is_symlink() or reviewed.stat().st_size != 4389:
            raise ValueError("air407 fixture missing or unexpected size")
        raw = base64.b64decode(reviewed.read_text(encoding="ascii").strip(), validate=True)
        if len(raw) != 3290 or hashlib.sha256(raw).hexdigest() != "ac1565fe2af946d1af897143b991d152fb39b0b15260a0a2c11f1373aacf2c21":
            raise ValueError("air407 fixture hash mismatch")
        air407.write_bytes(raw)
    else:
        air407.unlink(missing_ok=True)
