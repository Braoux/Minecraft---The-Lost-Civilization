"""Offline negative checks for the exact release exporter; no network or game."""
import importlib.util
import io
from pathlib import Path
import shutil
import sys
import tempfile
import zipfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("builder", ROOT/"tools/reproduce-playlab-010.py")
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
SOURCE=Path(sys.argv.pop(1)).resolve()

class Reproduce(unittest.TestCase):
    def setUp(self):
        self.d,self.files=b.contents(SOURCE)
    def test_exact_manifest(self):
        self.assertEqual(len(self.files),30)
        self.assertEqual(set(self.d["files"])|{"LAB-RELEASE.json"},set(self.files))
        self.assertFalse(any(n.endswith(".jar") for n in self.files))
    def test_roundtrip(self):
        one=b.archive_bytes(self.files)
        self.assertEqual(one,b.archive_bytes(self.files));b.verify_zip(one,self.files)
    def test_changed_member_refused(self):
        f=dict(self.files);f["LIRE-MOI.txt"]+=b"x"
        with self.assertRaises(ValueError):b.verify_zip(b.archive_bytes(f),self.files)
    def test_extra_member_refused(self):
        f=dict(self.files);f["secret.env"]=b"fake"
        with self.assertRaises(ValueError):b.verify_zip(b.archive_bytes(f),self.files)
    def test_unsafe_path(self):
        for name in ("../secret","/tmp/x","foo//x","foo/../x","a\\b"):
            with self.subTest(name=name),self.assertRaises(ValueError):b.read_exact(SOURCE,name)
    def test_wrong_source_refused(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)
            for name in self.d["files"]:
                if name.startswith(("lab/playable/","pack/")):
                    dest=p/name;dest.parent.mkdir(parents=True,exist_ok=True)
                    dest.write_bytes((SOURCE/name).read_bytes())
            with (p/"pack/core.index.json").open("ab") as f:f.write(b" ")
            with self.assertRaises(ValueError):b.contents(p)
    def test_symlink_refused(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);(p/"alias").symlink_to(SOURCE/"pack/core.index.json")
            with self.assertRaises(ValueError):b.read_exact(p,"alias")

if __name__=="__main__":unittest.main()
