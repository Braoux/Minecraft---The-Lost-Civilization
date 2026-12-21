import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).with_name("datapack")
F = "data/tlc_lab03/function/"
POS = r"(?:~(?:[0-4])?)(?: ~(?:[0-4])?){2}"
BLOCKS = {
    "offroad:wheel_mount[facing=west]",
    "offroad:wheel_mount[facing=east]",
    "simulated:white_portable_engine[facing=east,lit=false]",
    "simulated:physics_assembler[face=floor,facing=north]",
    "minecraft:oak_planks",
}

def point(s):
    return tuple(int(i[1:] or "0") for i in s.split())

def check(pack):
    assert set(pack) == {"pack.mcmeta", F + "spawn.mcfunction", F + "assemble.mcfunction", F + "private/place.mcfunction"}
    assert json.loads(pack["pack.mcmeta"])["pack"]["pack_format"] == 48
    gate, failure = pack[F + "spawn.mcfunction"].splitlines()
    assert failure.startswith("tellraw @s ")
    json.loads(failure.removeprefix("tellraw @s "))
    assert gate.startswith("execute ")
    corners = re.findall(r"if loaded (" + POS + r") ", gate)
    assert {point(x) for x in corners} == {(0,0,0),(0,0,4),(4,0,0),(4,0,4)}
    assert len(corners) == 4
    for pos in corners:
        gate = gate.replace("if loaded " + pos + " ", "", 1)
    guard = "unless entity @e[dx=4,dy=2,dz=4] "
    assert guard in gate
    gate = gate.replace(guard, "", 1)
    air = re.findall(r"if block (" + POS + r") minecraft:air ", gate)
    assert len(air) == 75
    assert {point(x) for x in air} == {(x,y,z) for x in range(5) for y in range(3) for z in range(5)}
    for pos in air:
        gate = gate.replace("if block " + pos + " minecraft:air ", "", 1)
    assert gate == "execute run return run function tlc_lab03:private/place"
    spots = []
    feedback = 0
    for line in pack[F + "private/place.mcfunction"].splitlines():
        if line.startswith("tellraw @s "):
            assert set(json.loads(line.removeprefix("tellraw @s "))) == {"text"}
            feedback += 1
            continue
        placement = re.fullmatch(r"setblock (" + POS + r") (\S+) keep", line)
        assert placement is not None, line
        pos, block = placement.groups()
        assert point(pos) in {point(x) for x in air}
        tire = '{CurrentStack:{id:"offroad:small_tire",count:1}}'
        if block.startswith("offroad:wheel_mount["):
            assert block.endswith(tire)
            block = block.removesuffix(tire)
        assert block in BLOCKS
        spots.append((point(pos), block))
    assert feedback == 1
    assert dict(spots) == {
        (1,1,1): "offroad:wheel_mount[facing=west]", (3,1,1): "offroad:wheel_mount[facing=east]",
        (1,1,3): "offroad:wheel_mount[facing=west]", (3,1,3): "offroad:wheel_mount[facing=east]",
        (2,1,3): "simulated:white_portable_engine[facing=east,lit=false]",
        (2,1,1): "minecraft:oak_planks", (2,1,2): "minecraft:oak_planks",
        (2,2,2): "simulated:physics_assembler[face=floor,facing=north]",
    }
    assert len(spots) == 8
    assembly, rejected = pack[F + "assemble.mcfunction"].splitlines()
    assert rejected.startswith("tellraw @s ")
    json.loads(rejected.removeprefix("tellraw @s "))
    suffix = " run return run sable assemble area ~1 ~1 ~1 ~3 ~1 ~3"
    prefix = "execute unless entity @e[dx=4,dy=2,dz=4] "
    assert assembly.startswith(prefix) and assembly.endswith(suffix)
    cells = re.findall(r"if block (" + POS + r") (\S+)(?: |$)", assembly[len(prefix):-len(suffix)])
    area = {(x,1,z): "minecraft:air" for x in range(1,4) for z in range(1,4)}
    assert len(cells) == 9
    for pos, block in spots:
        if pos in area:
            area[pos] = block
    assert {point(pos): block for pos,block in cells} == area
    assert assembly == prefix + " ".join("if block " + pos + " " + block for pos,block in cells) + suffix

class PackTest(unittest.TestCase):
    def setUp(self):
        self.pack = {p.relative_to(ROOT).as_posix():p.read_text(encoding="utf-8") for p in ROOT.rglob("*") if p.is_file()}

    def test_exact_pack(self):
        check(self.pack)

    def test_no_overwrite(self):
        self.pack[F + "private/place.mcfunction"] = self.pack[F + "private/place.mcfunction"].replace(" keep", " replace", 1)
        with self.assertRaises(AssertionError):
            check(self.pack)

    def test_missing_pad_cell_rejected(self):
        self.pack[F + "spawn.mcfunction"] = self.pack[F + "spawn.mcfunction"].replace("if block ~ ~ ~ minecraft:air ", "", 1)
        with self.assertRaises(AssertionError):
            check(self.pack)

    def test_assembly_excludes_floor(self):
        self.pack[F + "assemble.mcfunction"] = self.pack[F + "assemble.mcfunction"].replace("assemble area ~1 ~1 ~1", "assemble area ~1 ~ ~1")
        with self.assertRaises(AssertionError):
            check(self.pack)

    def test_bad_tire_rejected(self):
        self.pack[F + "private/place.mcfunction"] = self.pack[F + "private/place.mcfunction"].replace("offroad:small_tire", "minecraft:stone", 1)
        with self.assertRaises(AssertionError):
            check(self.pack)

    def test_no_auto_execution(self):
        self.pack["data/minecraft/tags/function/tick.json"] = '{"values":["tlc_lab03:spawn"]}'
        with self.assertRaises(AssertionError):
            check(self.pack)

if __name__ == "__main__":
    unittest.main()
