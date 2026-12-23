"""Synthetic receipt sequencing, no Docker or world. Real atomic FS test optional by environment."""
from dataclasses import replace
from io import BytesIO
import os
import stat
import sys
from types import SimpleNamespace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"server"))
import alpha_backup_receipt as B

ROOT=Path("C:/fixture-private-backups" if os.name=="nt" else "/fixture-private-backups")
ARC=ROOT/"alpha-20261223-123456-abc123ef.tar"
SHA="d"*64
RELEASE="a"*64
PACK="b"*64

def scope():
    return B.ClosedObservation("c"*64,"tlc-alpha-volume","2026-12-23T12:33:48Z",
        "2026-12-23T12:33:49.01Z","0.3.5","core-opening-lineage",RELEASE,PACK,
        "e"*64,"f"*64,True,0)

class ReceiptTests(unittest.TestCase):
    def harness(self,*,finish=None,valid=True,drift=False,old_names=()):
        before=scope(); after=before if finish is None else finish
        names={x.casefold() for x in old_names};calls=[];writes=[];seen=0
        def observe():
            calls.append("observe")
            return before if calls.count("observe")==1 else after
        def backup(witness):
            calls.append("backup")
            self.assertEqual(witness,before)
            return ARC,SHA
        def verify(path,sha):
            calls.append("verify")
            self.assertEqual((path,sha),(ARC,SHA));return valid
        def inspect(*args):
            calls.append("bind")
            self.assertEqual(args,(ARC,SHA,ROOT))
            return (1,2,10240,0,0),(1,3+(drift and calls.count("bind")>1),119,0,0)
        def publish(path,b):
            calls.append("publish")
            writes.append((path,b))
        with patch.object(B,"prior_names",lambda p:names),patch.object(B,"directory",lambda p:True), \
             patch.object(B,"inspect_backup",inspect),patch.object(B,"publish",publish):
            try:r=B.make_receipt(ROOT,observe,backup,verify)
            except (ValueError,OSError) as exc:r=exc
        return r,calls,writes
    def test_exact_sequence_and_fields(self):
        r,calls,writes=self.harness()
        self.assertEqual(r,B.receipt_for(ARC))
        self.assertEqual(calls,["observe","backup","bind","verify","bind","observe","bind","publish"])
        raw=writes[0][1];d=B.parse_receipt(raw)
        self.assertEqual(set(d),B.REQUIRED)
        self.assertEqual(d["archive_sha256"],SHA)
        self.assertEqual(d["release_manifest_sha256"],RELEASE)
        self.assertEqual(d["pack_sha256"],PACK)
        self.assertEqual(d["closed_proof"]["epoch_sha256"],scope().epoch_commitment())
        for secretish in (scope().container_id,scope().volume,scope().started_at,scope().finished_at,
                          scope().config_object_sha256,scope().lineage_observation_sha256):
            self.assertNotIn(secretish.encode(),raw)
        self.assertEqual(d["limit"],"local-proof-not-signature; no-migration-authority")
    def test_still_running_prohibits_backup(self):
        with patch.object(B,"prior_names",lambda p:set()):
            with self.assertRaises(ValueError):
                B.make_receipt(ROOT,lambda:replace(scope(),stopped=False),
                               lambda x:self.fail("backup called"),lambda *_:self.fail("verification called"))
    def test_nonzero_exit_and_reversed_epoch_refused(self):
        for change in ({"exit_code":1},{"exit_code":False},{"finished_at":"2026-12-23T12:31:00Z"},
                       {"finished_at":"2026-99-23T12:33:49Z"}):
            with self.assertRaises(ValueError):replace(scope(),**change).validate()
    def test_restart_replaced_config_release_pack_and_marker_refuse(self):
        for field in ("container_id","manifest_sha256","pack_sha256","config_object_sha256","lineage_observation_sha256",
                      "finished_at","volume"):
            other="1"*64 if field not in ("finished_at","volume") else (
                "2026-12-23T12:33:57Z" if field=="finished_at" else "new-volume")
            result,_,writes=self.harness(finish=replace(scope(),**{field:other}))
            self.assertIsInstance(result,ValueError);self.assertEqual(writes,[])
    def test_archive_pair_drift_or_prior_reuse(self):
        for options in ({"drift":True},{"old_names":[ARC.name]},{"old_names":[B.sidecar_for(ARC).name]},{"old_names":[ARC.name.upper()]},{"old_names":[B.receipt_for(ARC).name.upper()]}):
            result,_,writes=self.harness(**options)
            self.assertIsInstance(result,ValueError);self.assertEqual(writes,[])
    def test_verifier_boolean_explicit(self):
        for result in (False,None,1,{}):
            r,_,w=self.harness(valid=result)
            self.assertIsInstance(r,ValueError);self.assertEqual(w,[])
    def test_receipt_noncanonical_and_extensions_refused(self):
        d=B.receipt_for_evidence(scope(),ARC.name,10240,SHA)
        for raw in (b"{}",B.canonical({**d,"extra":"anything"}),B.canonical(d)+b" ",
                    B.canonical({**d,"archive_name":"../x.tar"}),B.canonical({**d,"archive_bytes":1})):
            with self.assertRaises(ValueError):B.parse_receipt(raw)
    def test_sidecar_exact_name_and_frontend_limits(self):
        ok=(SHA+"  "+ARC.name+"\r\n").encode()
        with patch.object(B,"token",lambda *_:(1,2,10240,0,0)):
            with patch.object(B,"small_read",lambda *_:(ok,(1,3,len(ok),0,0))):
                self.assertEqual(B.inspect_backup(ARC,SHA,ROOT)[0][2],10240)
                with self.assertRaises(ValueError):B.inspect_backup(ARC,"x"*64,ROOT)
            with patch.object(B,"small_read",lambda *_:(ok.replace(b".tar",b".zip"),(1,3,len(ok),0,0))):
                with self.assertRaises(ValueError):B.inspect_backup(ARC,SHA,ROOT)
    def test_verification_rechecks_receipt_and_expected_tar(self):
        target=B.receipt_for(ARC)
        raw=B.canonical(B.receipt_for_evidence(scope(),ARC.name,10240,SHA));calls=[]
        with patch.object(B,"small_read",lambda *_:(raw,(1,9,len(raw),0,0))), \
             patch.object(B,"inspect_backup",lambda *_:((1,2,10240,0,0),(1,3,118,0,0))):
            def verify(path,sha):calls.append((path,sha));return True
            self.assertEqual(B.verify_receipt_locally(target,ARC,verify)["archive_sha256"],SHA)
            self.assertEqual(calls,[(ARC,SHA)])
            with self.assertRaises(ValueError):B.verify_receipt_locally(ARC,ARC,verify)
    def test_atomic_no_replace_when_link_denied(self):
        class Writer(BytesIO):
            def fileno(self):return 9
            def close(self):pass
        target=B.receipt_for(ARC);tmp=ROOT/".receipt-test.part";calls=[]
        def race(src,dst):
            calls.append((src,dst))
            raise FileExistsError("simulated racing file")
        with patch.object(B,"directory",lambda p:True),patch.object(B,"prior_names",lambda p:set()),patch.object(B.os.path,"lexists",lambda _:False), \
             patch.object(B.tempfile,"mkstemp",return_value=(9,tmp)),patch.object(B.os,"fdopen",return_value=Writer()), \
             patch.object(B.os,"fchmod",lambda *_:None,create=True),patch.object(B.os,"fsync",lambda *_:None), \
             patch.object(B,"small_read",return_value=(b"candidate",(1,2,9,0,0))),patch.object(B.os,"link",race):
            with self.assertRaises(FileExistsError):B.publish(target,b"candidate")
        self.assertEqual(calls,[(tmp,target)])
    def test_exact_pinned_verifier_is_verify_only(self):
        calls=[]
        def execute(source,**kw):
            calls.append((source,kw));return {"files":1,"bytes":42,"session_lock_omitted":False}
        with patch.object(B,"support",lambda:(None,SimpleNamespace(verify_or_restore=execute))):
            self.assertIs(B.exact_verify_tar(ARC,SHA),True)
        self.assertEqual(calls,[(ARC,{"destination":None,"expected":SHA})])
    def test_epoch_commitment_binds_config_marker_and_version(self):
        for k,v in (("config_object_sha256","1"*64),("lineage_observation_sha256","2"*64),("release_version","0.3.6")):
            self.assertNotEqual(scope().epoch_commitment(),replace(scope(),**{k:v}).epoch_commitment())
    def test_casefold_inventory_and_existing_receipt(self):
        class Listing:
            def __enter__(self):return iter([SimpleNamespace(name=B.receipt_for(ARC).name.upper())])
            def __exit__(self,*_):return None
        with patch.object(B,"directory",return_value=True),patch.object(B.os,"scandir",return_value=Listing()):
            self.assertIn(B.receipt_for(ARC).name,B.prior_names(ROOT))
            with self.assertRaises(ValueError):B.publish(B.receipt_for(ARC),b"candidate")
    def test_link_and_ancestor_reparse_refused_even_when_resolve_claims_same(self):
        path=ROOT/"folder"/"receipt"
        def stat_at(p,which,mode,attrs):
            return SimpleNamespace(st_mode=mode if p==which else stat.S_IFDIR,st_file_attributes=attrs if p==which else 0)
        for affected,mode,attrs in ((path,stat.S_IFLNK,0),(path.parent,stat.S_IFDIR,0x400),
                                    (path,stat.S_IFREG,0x400)):
            with patch.object(Path,"resolve",lambda p:p),patch.object(Path,"lstat",lambda p:stat_at(p,affected,mode,attrs)):
                with self.assertRaises(ValueError):B.ancestor_guard(path)
    def test_hardlinked_file_stat_refused(self):
        st=SimpleNamespace(st_mode=stat.S_IFREG,st_nlink=2,st_ino=12,st_size=50)
        with self.assertRaises(ValueError):B.regular_stat(st,65536)
    @unittest.skipUnless(os.name=="posix","requires POSIX flags")
    def test_posix_opens_no_follow_and_fstat_must_match(self):
        path=ROOT/"receipt"
        st=SimpleNamespace(st_mode=stat.S_IFREG,st_nlink=1,st_ino=12,st_size=5,st_dev=1,st_mtime_ns=1,st_ctime_ns=1)
        other=SimpleNamespace(**vars(st));other.st_ino=13
        class Reader(BytesIO):
            def fileno(self):return 13
        with patch.object(B,"ancestor_guard",lambda p:p),patch.object(Path,"lstat",lambda p:st), \
             patch.object(B,"support",lambda:(SimpleNamespace(safe_path=lambda p:p),None)), \
             patch.object(B.os,"open",return_value=13) as op,patch.object(B.os,"fdopen",return_value=Reader(b"hello")), \
             patch.object(B.os,"fstat",return_value=other):
            with self.assertRaises(ValueError):B.small_read(path,64)
        self.assertTrue(op.call_args.args[1]&os.O_NOFOLLOW)
    def test_real_atomic_filesystem_no_clobber(self):
        try:td=tempfile.TemporaryDirectory()
        except OSError:self.skipTest("local temporary filesystem unavailable")
        with td as root:
            out=Path(root).resolve()/"receipt.json"
            B.publish(out,b"first")
            self.assertEqual(out.read_bytes(),b"first")
            with self.assertRaises(ValueError):B.publish(out,b"second")
            self.assertEqual(out.read_bytes(),b"first")

if __name__=="__main__":unittest.main()
