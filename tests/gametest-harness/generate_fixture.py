"""Write a tiny, original Minecraft structure template with a deterministic gzip header."""
import gzip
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
