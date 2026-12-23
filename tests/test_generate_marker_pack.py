import hashlib
import copy
import json
import re
import unittest
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"server"))

from generate_marker_pack import generate

FIXTURE = {"schema": 1, "namespace": "tlc_fixture", "anchor": [0, 64, 0],
           "footprint": {"min": [1, 64, 1], "max": [1, 64, 1]},
           "guards": [{"pos": [1, 64, 1], "state": "minecraft:air"},
                      {"pos": [2, 64, 2], "state": "minecraft:stone"}],
           "writes": [{"pos": [1, 64, 1], "state": "minecraft:stone_bricks"}]}


class PackTests(unittest.TestCase):
    def test_format_determinism_and_default_disabled(self):
        pack = generate(FIXTURE)
        self.assertEqual(pack, generate({**FIXTURE, "guards": FIXTURE["guards"][::-1]}))
        self.assertEqual(json.loads(pack["pack.mcmeta"])["pack"]["pack_format"], 48)
        self.assertEqual(json.loads(pack["data/minecraft/tags/function/load.json"])["values"], ["tlc_fixture:load"])
        self.assertNotIn(b"forceload", b"".join(pack.values()))
        self.assertNotIn(b"trigger", b"".join(pack.values()))
        get = lambda file: pack[f"data/tlc_fixture/function/{file}.mcfunction"].decode()
        self.assertIn('phase:"disabled"', get("load"))
        self.assertIn('phase:"placing"', get("load"))
        self.assertIn('"held_partial"', get("load"))
        self.assertIn('phase:"disabled"', get("arm"))
        self.assertIn("20t replace", get("arm"))
        self.assertIn("execute in minecraft:overworld if loaded", get("poll"))
        self.assertIn('phase:"armed"', get("poll").splitlines()[-1])
        self.assertNotIn("setblock", get("load") + get("arm") + get("poll"))

    def test_attempt_has_early_guards_entity_block_and_postflight(self):
        lines = generate(FIXTURE)["data/tlc_fixture/function/attempt.mcfunction"].decode().splitlines()
        locate = lambda fragment: next(i for i, line in enumerate(lines) if fragment in line)
        self.assertLess(locate('phase:"armed"'), locate("unless loaded"))
        self.assertLess(locate("unless loaded"), locate("unless block"))
        self.assertLess(locate('"held_geometry"'), locate("if entity"))
        self.assertLess(locate("if entity"), locate('phase set value "placing"'))
        self.assertLess(locate('phase set value "placing"'), locate("run setblock"))
        self.assertIn("minecraft:air run setblock 1 64 1 minecraft:stone_bricks keep", lines[locate("run setblock")])
        self.assertLess(locate("run setblock"), locate("controller.postflight set value 1b"))
        self.assertTrue(any("unless block 2 64 2 minecraft:stone" in line for line in lines[locate("controller.postflight set value 1b"):]))
        self.assertLess(locate('"held_partial"'), locate('"installed"'))

    def test_ground_read_only_full_footprint_and_bottom_up(self):
        plan = copy.deepcopy(FIXTURE)
        plan["guards"][1]["state"] = "minecraft:sand"
        plan["guards"].append({"pos": [3, 64, 3], "state": "minecraft:sandstone"})
        plan["footprint"] = {"min": [1, 63, 1], "max": [2, 64, 1]}
        for cell in ([1, 63, 1], [2, 63, 1], [2, 64, 1]):
            plan["guards"].append({"pos": cell, "state": "minecraft:air"})
        plan["writes"].append({"pos": [2, 63, 1], "state": "minecraft:stone"})
        attempt = generate(plan)["data/tlc_fixture/function/attempt.mcfunction"].decode()
        self.assertIn("unless block 2 64 2 minecraft:sand", attempt)
        self.assertIn("unless block 3 64 3 minecraft:sandstone", attempt)
        self.assertLess(attempt.index("run setblock 2 63 1"), attempt.index("run setblock 1 64 1"))
        for state in ("minecraft:sand", "minecraft:sandstone"):
            candidate = copy.deepcopy(plan)
            candidate["writes"][0]["state"] = state
            with self.assertRaisesRegex(ValueError, "block-state"):
                generate(candidate)
        plan["guards"].pop()
        with self.assertRaisesRegex(ValueError, "footprint-not-air-guarded"):
            generate(plan)

    def test_identity_binds_canonical_plan_and_every_phase_guard(self):
        original = generate(FIXTURE)
        other = copy.deepcopy(FIXTURE)
        other["writes"][0]["state"] = "minecraft:polished_andesite"
        changed = generate(other)
        def identity(pack):
            load = pack["data/tlc_fixture/function/load.mcfunction"].decode()
            return re.search(r'plan:"([a-f0-9]{64})"', load).group(1)
        self.assertNotEqual(identity(original), identity(changed))
        self.assertEqual(identity(original), identity(generate({**FIXTURE, "guards": FIXTURE["guards"][::-1]})))
        for pack in (original, changed):
            for filename, body in pack.items():
                if not filename.endswith(".mcfunction"):
                    continue
                for line in body.decode().splitlines():
                    if re.search(r'phase:"[a-z_]+"', line):
                        self.assertIn(f'schema:1,plan:"{identity(pack)}",phase:', line)
            load = pack["data/tlc_fixture/function/load.mcfunction"].decode().splitlines()[0]
            self.assertIn("unless data storage tlc_fixture:state controller run", load)

    def test_invalid_input_rejected(self):
        for mutate in (
            lambda p: p.update(namespace="tlc_x\nkill"),
            lambda p: p.update(extra="anything"),
            lambda p: p["guards"][0].update(state="minecraft:stone"),
            lambda p: p["guards"][1].update(pos=[16, 64, 2]),
            lambda p: p["writes"][0].update(state="minecraft:chest{Items:[]}"),
            lambda p: p["writes"][0].update(state="minecraft:stone\nkill"),
            lambda p: p["footprint"].update(max=[5, 64, 3]),
            lambda p: p["footprint"].update(min=[2, 64, 2]),
            lambda p: p["writes"].append(p["writes"][0]),
            lambda p: p["anchor"].__setitem__(1, True),
        ):
            plan = copy.deepcopy(FIXTURE)
            mutate(plan)
            with self.assertRaises(ValueError):
                generate(plan)



class SchemaTwoTests(unittest.TestCase):
    def test_schema_one_golden(self):
        actual={k:hashlib.sha256(v).hexdigest() for k,v in generate(FIXTURE).items()}
        self.assertEqual(actual,{'pack.mcmeta': 'b021b024caa53918a232b049dcebe176b423f4a25ba624df8eb5b430c05306f0', 'data/minecraft/tags/function/load.json': '8f73f57a482260b486bdfc99a462536aaeefd9094cda2f2c21fe84aa5f5aaa76', 'data/tlc_fixture/function/load.mcfunction': 'f3d89aabd9e683919c425825056cf9aa4e52ed11c810ef97e8868b2224a29269', 'data/tlc_fixture/function/arm.mcfunction': 'a8345a65d2feca4983f1c0d67b80f97746ecd6678f174e719f623d40dec46655', 'data/tlc_fixture/function/poll.mcfunction': '406985db93b1abe78c76ddd77c353953059c8b34cb50f23a319263ea922eb021', 'data/tlc_fixture/function/attempt.mcfunction': 'c80d2af831a4ebdd07271dc0243e97effbb6e151300e7c97280cc5aa48c1ead3'})

    def test_bounds_and_guarded_order(self):
        points=[[x,y,z] for y in range(64,68) for x in range(5) for z in range(5)]
        other=[[x,y,z] for y in range(68,70) for x in range(16) for z in range(16)]
        material=["smooth_sandstone", "cut_sandstone", "chiseled_sandstone", "sandstone",
                  "smooth_sandstone_slab[type=bottom,waterlogged=false]"]
        f={"schema":2,"namespace":"tlc_fixture","anchor":[0,64,0],
           "footprint":{"min":[0,64,0],"max":[4,67,4]},
           "guards":[{"pos":p,"state":"minecraft:air"} for p in points+other[:156]],
           "writes":[{"pos":p,"state":"minecraft:"+material[n%5]} for n,p in enumerate(points[:32][::-1])]}
        pack=generate(f)
        blob=pack["data/tlc_fixture/function/attempt.mcfunction"].decode()
        self.assertIn("@e[x=0,y=64,z=0,dx=4,dy=3,dz=4,limit=1]",blob)
        self.assertIn('schema:2,plan:',blob)
        self.assertNotIn(b"forceload",b"".join(pack.values()))
        self.assertNotIn(b"setblock",pack["data/tlc_fixture/function/load.mcfunction"])
        writes=[line for line in blob.splitlines() if "run setblock" in line]
        self.assertEqual(len(writes),32)
        self.assertEqual([int(line.split("run setblock ")[1].split()[1]) for line in writes],sorted(int(line.split("run setblock ")[1].split()[1]) for line in writes))
        for edit,reason in (
            (lambda p:p["guards"].append({"pos":other[156],"state":"minecraft:air"}),"list-bound"),
            (lambda p:p["writes"].append({"pos":points[32],"state":"minecraft:sandstone"}),"list-bound"),
            (lambda p:p["guards"].pop(90),"footprint-not-air-guarded"),
            (lambda p:p["guards"][0].update(state="minecraft:stone"),"write-not-air-guarded"),
            (lambda p:p["footprint"]["max"].__setitem__(1,68),"footprint-bound"),
            (lambda p:p["guards"][-1]["pos"].__setitem__(0,16),"cross-chunk"),
            (lambda p:p["writes"][0].update(state="minecraft:sand"),"block-state"),
            (lambda p:p["writes"][0].update(state="minecraft:smooth_sandstone_slab[type=top,waterlogged=false]"),"block-state"),
            (lambda p:p["writes"][0].update(state="minecraft:chest"),"block-state"),
            (lambda p:p.update(schema=True),"plan-schema"),
        ):
            candidate=copy.deepcopy(f);edit(candidate)
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError,reason):generate(candidate)

    def test_schema_separates_identity_without_enabling(self):
        v1=generate(FIXTURE)
        v2=generate({**FIXTURE,"schema":2})
        read=lambda p: p["data/tlc_fixture/function/load.mcfunction"].decode()
        self.assertNotEqual(re.search(r'plan:"([a-f0-9]+)"',read(v1))[1],re.search(r'plan:"([a-f0-9]+)"',read(v2))[1])
        self.assertIn('phase:"disabled"',read(v2))
        self.assertIn('phase set value "held_partial"',read(v2))

if __name__ == "__main__":
    unittest.main()
