"""Offline synthetic Docker TAR shape; no Docker, real world or account."""
import hashlib
import io
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

SERVER=Path(__file__).resolve().parents[1]/"server"
sys.path.insert(0,str(SERVER))
import alpha_tar_restore as restore


class AlphaTarTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        self.archive=self.root/"alpha-synthetic.tar"
        self.dest=self.root/"new-world"
        self.entries=[
            ("world",None,tarfile.DIRTYPE),
            ("world/level.dat",b"fixture-level",tarfile.REGTYPE),
            ("world/region/r.0.0.mca",b"fixture-region",tarfile.REGTYPE),
            ("world/playerdata/fixture.dat",b"fixture-player",tarfile.REGTYPE),
            ("world/empty",None,tarfile.DIRTYPE),
            ("world/session.lock",b"stale-lock",tarfile.REGTYPE)]
    def tearDown(self):
        self.temp.cleanup()
    def pin(self):
        digest=hashlib.sha256(self.archive.read_bytes()).hexdigest()
        self.archive.with_suffix(".tar.sha256").write_text(f"{digest}  {self.archive.name}\n",encoding="ascii")
        return digest
    def make(self,entries=None,fmt=tarfile.PAX_FORMAT):
        with tarfile.open(self.archive,"w",format=fmt) as t:
            for n,data,kind in (entries if entries is not None else self.entries):
                info=tarfile.TarInfo(n)
                info.type=kind
                if kind in (tarfile.SYMTYPE,tarfile.LNKTYPE):info.linkname="elsewhere"
                if data is not None:
                    info.size=len(data)
                    t.addfile(info,io.BytesIO(data))
                else:t.addfile(info)
        return self.pin()
    def reject(self):
        with self.assertRaises((ValueError,OSError,tarfile.TarError)):
            restore.verify_or_restore(self.archive,self.dest)
        self.assertFalse(self.dest.exists())
    def test_verify_restore_all_bytes(self):
        digest=self.make()
        original=self.archive.read_bytes()
        audit=restore.verify_or_restore(self.archive,expected=digest)
        self.assertEqual(audit,{"files":3,"bytes":41,"session_lock_omitted":True})
        self.assertFalse(self.dest.exists())
        self.assertEqual(restore.verify_or_restore(self.archive,self.dest,digest),audit)
        for n,data,kind in self.entries:
            if kind==tarfile.REGTYPE and n!="world/session.lock":
                self.assertEqual((self.dest/n[6:]).read_bytes(),data)
        self.assertTrue((self.dest/"empty").is_dir())
        self.assertFalse((self.dest/"session.lock").exists())
        self.assertEqual(self.archive.read_bytes(),original)
    def test_cli(self):
        self.make()
        proc=subprocess.run([sys.executable,str(SERVER/"alpha_tar_restore.py"),str(self.archive),"--restore-to",str(self.dest)],capture_output=True,text=True)
        self.assertEqual(proc.returncode,0,proc.stderr)
        self.assertTrue((self.dest/"level.dat").exists())
    def test_existing_target_never_overwritten(self):
        self.make();self.dest.mkdir();p=self.dest/"level.dat";p.write_bytes(b"untouched")
        with self.assertRaises(ValueError):restore.verify_or_restore(self.archive,self.dest)
        self.assertEqual(p.read_bytes(),b"untouched")
    def test_wrong_expected(self):
        self.make()
        with self.assertRaises(ValueError):restore.verify_or_restore(self.archive,self.dest,"0"*64)
        self.assertFalse(self.dest.exists())
    def test_bad_sidecar_name(self):
        digest=self.make();self.archive.with_suffix(".tar.sha256").write_text(digest+"  wrong.tar\n")
        self.reject()
    def test_corruption(self):
        self.make()
        with self.archive.open("r+b") as f:f.seek(1024);f.write(b"BAD")
        self.reject()
    def test_missing_level(self):
        self.make([e for e in self.entries if e[0]!="world/level.dat"]);self.reject()
    def test_traversal(self):
        self.make(self.entries+[("world/../escape",b"x",tarfile.REGTYPE)]);self.reject()
    def test_outside_root(self):
        self.make(self.entries+[("other/evil",b"x",tarfile.REGTYPE)]);self.reject()
    def test_absolute(self):
        self.make(self.entries+[("/outside",b"x",tarfile.REGTYPE)]);self.reject()
    def test_duplicate(self):
        self.make(self.entries+[self.entries[1]]);self.reject()
    def test_case_collision(self):
        self.make(self.entries+[("world/REGION/a",b"x",tarfile.REGTYPE)]);self.reject()
    def test_nfc_collision(self):
        self.make(self.entries+[("world/é/x",b"x",tarfile.REGTYPE),("world/é/y",b"y",tarfile.REGTYPE)]);self.reject()
    def test_file_parent_conflict(self):
        self.make(self.entries+[("world/region",b"x",tarfile.REGTYPE)]);self.reject()
    def test_windows_reserved(self):
        self.make(self.entries+[("world/CON.txt",b"x",tarfile.REGTYPE)]);self.reject()
    def test_symlink(self):
        self.make(self.entries+[("world/link",None,tarfile.SYMTYPE)]);self.reject()
    def test_hardlink(self):
        self.make(self.entries+[("world/link",None,tarfile.LNKTYPE)]);self.reject()
    def test_fifo(self):
        self.make(self.entries+[("world/fifo",None,tarfile.FIFOTYPE)]);self.reject()
    def test_lock_dir(self):
        self.make([e for e in self.entries if e[0]!="world/session.lock"]+[("world/session.lock",None,tarfile.DIRTYPE)]);self.reject()
    def test_truncated_end_rehashed(self):
        self.make()
        with tarfile.open(self.archive) as t:t.getmembers();end=t.offset
        self.archive.write_bytes(self.archive.read_bytes()[:end+512]);self.pin();self.reject()
    def test_hidden_suffix_rehashed(self):
        self.make()
        with self.archive.open("ab") as f:f.write(b"x"+b"\0"*511)
        self.pin();self.reject()
    def test_bound(self):
        self.make()
        with patch.object(restore,"MAX_ARCHIVE",512):self.reject()
    def test_pax_longname(self):
        n="world/"+"a"*120+"/data"
        self.make(self.entries+[(n,b"ok",tarfile.REGTYPE)])
        restore.verify_or_restore(self.archive,self.dest)
        self.assertEqual((self.dest/n[6:]).read_bytes(),b"ok")
    def test_gnu_longname(self):
        n="world/"+"b"*120+"/data"
        self.make(self.entries+[(n,b"ok",tarfile.REGTYPE)],tarfile.GNU_FORMAT)
        restore.verify_or_restore(self.archive,self.dest)
        self.assertEqual((self.dest/n[6:]).read_bytes(),b"ok")
    def test_lock_case_variant(self):
        self.make([e for e in self.entries if e[0]!="world/session.lock"]+[("world/SESSION.LOCK",b"x",tarfile.REGTYPE)]);self.reject()
    def test_lock_as_parent(self):
        self.make([e for e in self.entries if e[0]!="world/session.lock"]+[("world/session.lock/x",b"x",tarfile.REGTYPE)]);self.reject()
    def test_global_pax_refusal(self):
        with tarfile.open(self.archive,"w",format=tarfile.PAX_FORMAT,pax_headers={"comment":"global"}) as t:
            i=tarfile.TarInfo("world/level.dat");i.size=1;t.addfile(i,io.BytesIO(b"x"))
        self.pin();self.reject()
    def test_local_pax_unknown_key(self):
        with tarfile.open(self.archive,"w",format=tarfile.PAX_FORMAT) as t:
            i=tarfile.TarInfo("world/level.dat");i.size=1;i.pax_headers={"comment":"unknown"}
            t.addfile(i,io.BytesIO(b"x"))
        self.pin();self.reject()
    def test_three_consecutive_controls(self):
        control=tarfile.TarInfo("long");control.type=tarfile.GNUTYPE_LONGNAME
        payload=b"world/level.dat\0"
        control.size=len(payload)
        header=control.tobuf(format=tarfile.GNU_FORMAT)+payload.ljust(512,b"\0")
        level=tarfile.TarInfo("x");level.size=1
        self.archive.write_bytes(header*3+level.tobuf()+b"x".ljust(512,b"\0")+bytes(1024))
        self.pin();self.reject()
    def test_pax_size_refusal(self):
        with tarfile.open(self.archive,"w",format=tarfile.PAX_FORMAT) as t:
            i=tarfile.TarInfo("world/level.dat");i.size=1;i.pax_headers={"size":"1"}
            t.addfile(i,io.BytesIO(b"x"))
        self.pin();self.reject()
    def test_changes_during_copy_refused(self):
        self.make()
        original_measure=restore.measure
        calls=0;attempted=False
        def tamper(src,*args):
            nonlocal calls,attempted
            result=original_measure(src,*args)
            calls+=1
            if calls == 2:
                attempted=True
                with self.archive.open("r+b") as f:
                    f.seek(1024);f.write(b"x")
            return result
        with patch.object(restore,"measure",tamper):
            expected=(ValueError,tarfile.TarError,PermissionError) if os.name=="nt" else (ValueError,tarfile.TarError)
            with self.assertRaises(expected):
                restore.verify_or_restore(self.archive,self.dest)
        self.assertTrue(attempted,"tamper must have reached actual TAR copy")
        # Possible partial copy is retained, never silently accepted or reused.
        self.assertTrue(self.dest.exists())
        with self.assertRaises(ValueError):
            restore.verify_or_restore(self.archive,self.dest)
    @unittest.skipUnless(os.name=="nt","requires real Win32 handles")
    def test_windows_same_bytes_are_not_same_object(self):
        self.make()
        peer=self.root/"peer.tar";peer.write_bytes(self.archive.read_bytes())
        api=restore.windows_api()
        _,before=restore.regular(self.archive)
        _,peer_before=restore.regular(peer)
        with api.open(self.archive) as own,api.open(peer) as distinct:
            token=api.snapshot(own);other=api.snapshot(distinct)
            self.assertNotEqual(token[:2],other[:2])
            self.assertEqual(own.read(),distinct.read())
            restore.windows_unchanged(self.archive,before,own,token)
            with self.assertRaises(ValueError):
                restore.windows_unchanged(peer,peer_before,own,token)

    @unittest.skipUnless(os.name=="nt","requires real Win32 handles")
    def test_windows_deep_metadata_change_detected_without_content_change(self):
        self.make()
        path=self.archive;api=restore.windows_api()
        content=path.read_bytes()
        with api.open(path) as old:
            token=api.snapshot(old)
        st=path.stat()
        os.utime(path,ns=(st.st_atime_ns,st.st_mtime_ns-60_000_000_000))
        _,new_path=restore.regular(path)
        with api.open(path) as fresh:
            update=api.snapshot(fresh)
            self.assertEqual(token[:2],update[:2])
            self.assertNotEqual(token[5],update[5])
            self.assertEqual(fresh.read(),content)
            with self.assertRaises(ValueError):
                restore.windows_unchanged(path,new_path,fresh,token)

    def test_windows_identity_guard_never_mixes_path_and_handle_times(self):
        path=self.archive
        class PathStat:
            st_dev=11;st_ino=12;st_size=321;st_mtime_ns=777;st_ctime_ns=100
        class PathProxy:
            def lstat(self):return PathStat()
        final=PathProxy()
        class Peer:
            def __enter__(self):return self
            def __exit__(self,*_):return None
        class Api:
            def __init__(self):self.delta=False
            def snapshot(self,fp):
                changed=444 if not self.delta or not isinstance(fp,Peer) else 555
                return (11,b"fixture-id",321,1,100,777,changed,32)
            def open(self,path):return Peer()
        api=Api()
        own=object()
        with patch.object(restore,"regular",return_value=(path,PathStat())),patch.object(restore,"windows_api",return_value=api):
            restore.windows_unchanged(final,PathStat(),own,api.snapshot(own))
            api.delta=True
            with self.assertRaises(ValueError):
                restore.windows_unchanged(final,PathStat(),own,api.snapshot(own))

    def test_source_link(self):
        self.make()
        alt=self.root/"alias.tar"
        try:alt.symlink_to(self.archive)
        except OSError:self.skipTest("symlink unavailable")
        with self.assertRaises(ValueError):restore.verify_or_restore(alt,self.dest)
        self.assertFalse(self.dest.exists())


if __name__=="__main__":unittest.main()
