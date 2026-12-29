"""Offline publication checks; all output lives in disposable temporary directories."""
import contextlib
import io
import os
from pathlib import Path, PureWindowsPath
import stat
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import build_graphics as r1
import build_graphics_r2 as r2


def fixture(names):
    return {name: name.encode() for name in sorted(names)}


class GraphicsPublicationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        # Resolve the fixture root to avoid platform-specific temporary aliases.
        self.root = Path(self.temp.name).resolve()
        self.out = self.root / "dist"
        self.entries = fixture(r1.R1_OUTPUTS)

    def test_create_and_identical_reuse_no_rewrite(self):
        created = r1.publish_candidates(self.out, self.entries)
        self.assertEqual(len(created), 3)
        self.assertTrue(all(is_new for _, is_new in created))
        before = {}
        for path, _ in created:
            self.assertEqual(path.read_bytes(), self.entries[path.name])
            os.utime(path, (1_500_000_000, 1_500_000_000))
            st = path.stat()
            before[path] = (st.st_dev, st.st_ino, st.st_mtime_ns)
        reused = r1.publish_candidates(self.out, self.entries)
        self.assertTrue(all(not is_new for _, is_new in reused))
        for path, _ in reused:
            st = path.stat()
            self.assertEqual((st.st_dev, st.st_ino, st.st_mtime_ns), before[path])
            self.assertEqual(path.read_bytes(), self.entries[path.name])

    def test_late_conflict_preserves_all_known_entries(self):
        self.out.mkdir()
        entries = fixture(r1.R2_OUTPUTS)
        entries[r1.LAB_OUTPUT] = b"new lab candidate"
        first = self.out / next(iter(entries))
        first.write_bytes(entries[first.name])
        lab = self.out / r1.LAB_OUTPUT
        lab.parent.mkdir()
        lab.write_bytes(b"old lab candidate")
        with self.assertRaises(ValueError):
            r1.publish_candidates(self.out, entries)
        self.assertEqual(first.read_bytes(), entries[first.name])
        self.assertEqual(lab.read_bytes(), b"old lab candidate")
        self.assertEqual({p.relative_to(self.out).as_posix() for p in self.out.rglob("*.mrpack")},
                         {first.name, r1.LAB_OUTPUT})

    def test_new_r2_lab_child_remains_separate(self):
        entries = fixture(r1.R2_OUTPUTS | {r1.LAB_OUTPUT})
        result = r1.publish_candidates(self.out, entries)
        self.assertEqual(len(result), 5)
        self.assertEqual((self.out / r1.LAB_OUTPUT).read_bytes(), entries[r1.LAB_OUTPUT])
        self.assertEqual(len(list(self.out.glob("*.mrpack"))), 4)

    def test_wrong_regular_file_same_size_refused(self):
        self.out.mkdir()
        last = self.out / list(self.entries)[-1]
        wrong = bytes([0x41]) * len(self.entries[last.name])
        last.write_bytes(wrong)
        with self.assertRaises(ValueError):
            r1.publish_candidates(self.out, self.entries)
        self.assertEqual(list(self.out.iterdir()), [last])
        self.assertEqual(last.read_bytes(), wrong)

    def test_missing_parent_and_unknown_family_refused(self):
        with self.assertRaises(ValueError):
            r1.publish_candidates(self.root / "absent" / "dist", self.entries)
        self.assertFalse((self.root / "absent").exists())
        with self.assertRaises(ValueError):
            r1.publish_candidates(self.out, {**self.entries, "../bad.mrpack": b"x"})
        self.assertFalse(self.out.exists())

    def test_lexical_traversal_and_clone_root_refused(self):
        for out in (self.root / "x" / ".." / "dist", r1.HERE.parent):
            with self.subTest():
                with self.assertRaises(ValueError):
                    r1.publish_candidates(out, self.entries)
        self.assertFalse((self.root / "x").exists())

    def test_posix_double_root_alias_refused(self):
        if os.name == "nt":
            self.skipTest("POSIX double-root spelling only")
        alias = Path("//" + str(self.root).lstrip("/") + "/dist")
        self.assertEqual(alias.anchor, "//")
        with self.assertRaises(ValueError):
            r1.publish_candidates(alias, self.entries)
        self.assertFalse(self.out.exists())

    def test_windows_ambiguous_path_syntax(self):
        for raw in (r"C:relative", r"\folder", r"\\server\share\dist",
                    r"\\?\C:\folder\dist", r"C:\clone\pack.",
                    r"C:\clone\pack ", r"C:\clone\PACK~1",
                    r"C:\clone\NUL.txt", r"C:\clone\COM¹",
                    r"C:\clone\dist:stream"):
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):
                    r1._require_output_syntax(PureWindowsPath(raw), windows=True)
        for raw in (r"C:\normal folder\dist", r"dist\alternative"):
            r1._require_output_syntax(PureWindowsPath(raw), windows=True)

    def test_actual_windows_trailing_alias_refused(self):
        if os.name != "nt":
            self.skipTest("Windows directory spelling only")
        original = self.root / "ordinary"
        original.mkdir()
        for suffix in (".", " "):
            alias = Path(str(original) + suffix)
            with self.subTest(suffix=suffix):
                with self.assertRaises(ValueError):
                    r1.publish_candidates(alias, self.entries)
        self.assertEqual(list(original.iterdir()), [])

    def test_actual_windows_short_alias_if_available(self):
        if os.name != "nt":
            self.skipTest("Windows 8.3 spelling only")
        import ctypes
        from ctypes import wintypes
        original = self.root / "Long Directory Name For Alias"
        original.mkdir()
        short_name = ctypes.WinDLL("kernel32", use_last_error=True).GetShortPathNameW
        short_name.argtypes = [wintypes.LPCWSTR, wintypes.LPWSTR, wintypes.DWORD]
        short_name.restype = wintypes.DWORD
        buf = ctypes.create_unicode_buffer(32768)
        size = short_name(str(original), buf, len(buf))
        if not 0 < size < len(buf) or Path(buf.value) == original:
            self.skipTest("distinct short alias unavailable")
        alias = Path(buf.value)
        self.assertTrue(alias.is_dir())
        with self.assertRaises(ValueError):
            r1.publish_candidates(alias / "dist", self.entries)
        self.assertEqual(list(original.iterdir()), [])

    def test_canonical_alias_guard_before_any_write(self):
        parent = self.root / "ordinary"
        parent.mkdir()
        actual = self.root / "actual"
        actual.mkdir()
        real_resolve = Path.resolve
        def interpose(path, *args, **kwargs):
            if path == parent:
                return actual
            return real_resolve(path, *args, **kwargs)
        with patch.object(Path, "resolve", interpose):
            with self.assertRaises(ValueError):
                r1.publish_candidates(parent / "dist", self.entries)
        self.assertEqual(list(parent.iterdir()), [])
        self.assertEqual(list(actual.iterdir()), [])

    def test_target_directory_refused_before_any_file(self):
        self.out.mkdir()
        target = self.out / list(self.entries)[-1]
        target.mkdir()
        with self.assertRaises(ValueError):
            r1.publish_candidates(self.out, self.entries)
        self.assertEqual(list(self.out.iterdir()), [target])

    def test_symlink_directory_and_target_refused_if_supported(self):
        other = self.root / "other"
        other.mkdir()
        try:
            self.out.symlink_to(other, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("symlink creation unavailable")
        with self.assertRaises(ValueError):
            r1.publish_candidates(self.out, self.entries)
        self.assertEqual(list(other.iterdir()), [])
        self.out.unlink()
        self.out.mkdir()
        name = list(self.entries)[-1]
        outside = other / "old.mrpack"
        outside.write_bytes(self.entries[name])
        (self.out / name).symlink_to(outside)
        with self.assertRaises(ValueError):
            r1.publish_candidates(self.out, self.entries)
        self.assertEqual(outside.read_bytes(), self.entries[name])
        self.assertEqual(len(list(self.out.iterdir())), 1)

    def test_hardlinked_exact_file_refused_if_supported(self):
        self.out.mkdir()
        name = list(self.entries)[-1]
        outside = self.root / "old.mrpack"
        outside.write_bytes(self.entries[name])
        try:
            os.link(outside, self.out / name)
        except (OSError, NotImplementedError):
            self.skipTest("hardlink creation unavailable")
        with self.assertRaises(ValueError):
            r1.publish_candidates(self.out, self.entries)
        self.assertEqual(outside.read_bytes(), self.entries[name])
        self.assertEqual(len(list(self.out.iterdir())), 1)

    def test_reparse_attribute_refuses_even_ordinary_mode(self):
        info = SimpleNamespace(st_mode=stat.S_IFDIR, st_ino=1, st_nlink=1,
                               st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT)
        self.assertFalse(r1._plain_stat(info, True))

    def test_exclusive_race_refuses_without_overwrite(self):
        self.out.mkdir()
        first = self.out / next(iter(self.entries))
        real_open = Path.open
        def interpose(path, mode="r", *args, **kwargs):
            if path == first and mode == "xb":
                with real_open(path, "xb") as outsider:
                    outsider.write(b"concurrent file")
            return real_open(path, mode, *args, **kwargs)
        with patch.object(Path, "open", interpose):
            with self.assertRaises(FileExistsError):
                r1.publish_candidates(self.out, self.entries)
        self.assertEqual(first.read_bytes(), b"concurrent file")

    def test_later_io_failure_keeps_previous_created_file(self):
        names = list(self.entries)
        first, second = self.out / names[0], self.out / names[1]
        real_open = Path.open
        def interpose(path, mode="r", *args, **kwargs):
            if path == second and mode == "xb":
                raise OSError("synthetic stop")
            return real_open(path, mode, *args, **kwargs)
        with patch.object(Path, "open", interpose):
            with self.assertRaises(OSError):
                r1.publish_candidates(self.out, self.entries)
        self.assertEqual(first.read_bytes(), self.entries[names[0]])
        self.assertFalse(second.exists())

    def test_both_cli_exact_pack_bytes_and_check_no_write(self):
        r1_out = self.root / "r1"
        r2_out = self.root / "r2"
        with contextlib.redirect_stdout(io.StringIO()):
            with patch("sys.argv", ["build_graphics.py", "--out", str(r1_out), "--check"]):
                r1.main()
            r2.main(["--out", str(r2_out), "--include-unified-lab", "--check"])
            self.assertFalse(r1_out.exists())
            self.assertFalse(r2_out.exists())
            with patch("sys.argv", ["build_graphics.py", "--out", str(r1_out)]):
                r1.main()
            r2.main(["--out", str(r2_out), "--include-unified-lab"])
        for profile, data in r1.packs(*r1.load_inputs()).items():
            self.assertEqual((r1_out / f"tlc-alpha-0.3.5-graphics-{profile}.mrpack").read_bytes(), data)
        for profile, data in r2.archives(*r2.load(), include_lab=True).items():
            name = r1.LAB_OUTPUT if profile == r2.LAB else f"tlc-alpha-0.3.5-graphics-r2-{profile}.mrpack"
            self.assertEqual((r2_out / name).read_bytes(), data)

if __name__ == "__main__":
    unittest.main()
