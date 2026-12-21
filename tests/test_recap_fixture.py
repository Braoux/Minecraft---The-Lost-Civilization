"""Check the closed command surface of the tiny recap datapack, without Minecraft."""
import json
from pathlib import Path
import unittest

PACK = Path(__file__).resolve().parents[1] / "campaign" / "recap-fixture"
FN = "data/tlc_recap_fixture/function"
TAG = "data/minecraft/tags/function"


def verify(files):
    assert set(files) == {"pack.mcmeta", f"{TAG}/load.json", f"{TAG}/tick.json",
                         f"{FN}/load.mcfunction", f"{FN}/tick.mcfunction",
                         f"{FN}/detail.mcfunction"}
    assert json.loads(files["pack.mcmeta"])["pack"]["pack_format"] == 48
    for name in ("load", "tick"):
        assert json.loads(files[f"{TAG}/{name}.json"]) == {
            "values": [f"tlc_recap_fixture:{name}"]}
    assert files[f"{FN}/load.mcfunction"].splitlines() == [
        "scoreboard objectives add tlc_recap trigger"]
    entry, dispatch, *cleanup = files[f"{FN}/tick.mcfunction"].splitlines()
    prefix = "execute as @a[scores={tlc_recap=1}] run tellraw @s "
    assert entry.startswith(prefix)
    assert json.loads(entry[len(prefix):]) == {
        "text": "Carnet commun. Pour lire les faits déjà partagés : /trigger tlc_recap set 2."}
    assert dispatch == "execute as @a[scores={tlc_recap=2}] run function tlc_recap_fixture:detail"
    assert cleanup == ["scoreboard players reset @a[scores={tlc_recap=..-1}] tlc_recap",
                       "scoreboard players reset @a[scores={tlc_recap=1..}] tlc_recap",
                       "scoreboard players enable @a tlc_recap"]
    for polarity, line, expected in zip(
            ("if", "unless"), files[f"{FN}/detail.mcfunction"].splitlines(),
            ("Fait fictif A.", "Aucun fait partagé dans ce carnet."), strict=True):
        prefix = (f"execute {polarity} data storage tlc_recap_fixture:world "
                  "facts{schema:1b,a:1b} run tellraw @s ")
        assert line.startswith(prefix)
        assert json.loads(line[len(prefix):]) == {"text": expected}


class RecapFixtureTest(unittest.TestCase):
    def setUp(self):
        self.files = {p.relative_to(PACK).as_posix(): p.read_text(encoding="utf-8")
                      for p in PACK.rglob("*") if p.is_file()}

    def test_exact_pack(self):
        verify(self.files)

    def test_denied_changes(self):
        for file, before, after in (
            ("detail", "tellraw @s", "tellraw @a"),
            ("detail", "schema:1b,a:1b", "schema:1b"),
            ("tick", "tlc_recap=2", "tlc_recap=1.."),
            ("load", "scoreboard objectives", "data modify storage world x set value 1\nscoreboard objectives"),
        ):
            with self.subTest(file=file, after=after):
                path = f"{FN}/{file}.mcfunction"
                changed = dict(self.files)
                changed[path] = changed[path].replace(before, after, 1)
                with self.assertRaises(AssertionError):
                    verify(changed)


if __name__ == "__main__":
    unittest.main()
