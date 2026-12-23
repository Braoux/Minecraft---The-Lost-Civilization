import unittest
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"server"))

from build_anvil_region import HEADER, SECTOR, build_region, parse_region


def region(*entries):
    value = bytearray(HEADER)
    for slot, codec, payload, timestamp in entries:
        start = len(value) // SECTOR
        record = (1 + len(payload)).to_bytes(4, "big") + bytes([codec]) + payload
        count = (len(record) + SECTOR - 1) // SECTOR
        off = slot * 4
        value[off:off + 4] = ((start << 8) | count).to_bytes(4, "big")
        value[SECTOR + off:SECTOR + off + 4] = timestamp.to_bytes(4, "big")
        value.extend(record + b"~" * (count * SECTOR - len(record)))
    return bytes(value)


class BuilderTests(unittest.TestCase):
    def setUp(self):
        self.base = region((2, 1, b"base-fixture", 5))
        self.donor = region((7, 3, b"donor-fixture", 9), (8, 2, b"unrelated", 4))
        self.accept = lambda *args: True

    def test_create_region_and_validate_external_input(self):
        seen = []
        def check(*args):
            seen.append(args)
            return True
        out = build_region(None, self.donor, [7], validator=check)
        self.assertEqual(seen, [(7, 3, b"donor-fixture", 9)])
        self.assertEqual(set(parse_region(out)), {7})
        self.assertNotIn(b"unrelated", out)
        self.assertNotIn(b"~", out)

    def test_base_preserved_even_outside_records(self):
        old = self.base + b"!" * SECTOR
        out = build_region(old, self.donor, [7], validator=self.accept)
        masked = bytearray(out[:len(old)])
        for off in (7 * 4, SECTOR + 7 * 4):
            masked[off:off + 4] = old[off:off + 4]
        self.assertEqual(bytes(masked), old)
        self.assertEqual(parse_region(out)[7].start, len(old) // SECTOR)
        self.assertEqual(parse_region(out)[2], parse_region(old)[2])

    def test_selection_validation_fails_closed(self):
        for slots in ([], [7, 7], [True], [-1], [1024], [42]):
            with self.assertRaises(ValueError):
                build_region(self.base, self.donor, slots, validator=self.accept)
        with self.assertRaisesRegex(ValueError, "occupied"):
            build_region(region((7, 3, b"old", 2)), self.donor, [7], validator=self.accept)
        for validator in (None, lambda *args: 1, lambda *args: False):
            with self.assertRaises(ValueError):
                build_region(self.base, self.donor, [7], validator=validator)
        with self.assertRaises(TypeError):
            build_region(self.base, self.donor, [7])

    def test_bad_region_and_external_codec(self):
        for payload, reason in ((self.donor[:-1], "region-size"),
                                (region((7, 3, b"x", 0)), "orphan-header"),
                                (region((7, 130, b"", 3)), "selected-codec"),
                                (region((7, 4, b"x", 3)), "selected-codec")):
            with self.assertRaisesRegex(ValueError, reason):
                build_region(self.base, payload, [7], validator=self.accept)
        donor = bytearray(self.donor)
        donor[32:36] = donor[28:32]
        with self.assertRaisesRegex(ValueError, "overlapping"):
            build_region(self.base, bytes(donor), [7], validator=self.accept)
        donor = bytearray(self.donor)
        donor[HEADER:HEADER + 4] = SECTOR.to_bytes(4, "big")
        with self.assertRaisesRegex(ValueError, "framing"):
            build_region(self.base, bytes(donor), [7], validator=self.accept)


if __name__ == "__main__":
    unittest.main()
