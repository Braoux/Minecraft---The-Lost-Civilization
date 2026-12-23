#!/usr/bin/env python3
"""Offline tests of pinned prefetch runner: synthetic child processes only, no Gradle."""
import contextlib
import hashlib
import io
import os
import stat
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

SOURCE=Path(__file__).with_name("run_ground289_balanced_prefetch.py")
PIN="7f80514bd0a5d595c6881949e155f0bc4b0407bb2640796da825cd5ffa245e87"
raw=SOURCE.read_bytes()
if hashlib.sha256(raw).hexdigest()!=PIN:raise RuntimeError("helper pin mismatch")
H={"__name__":"prefetch_test_subject","__file__":str(SOURCE)}
exec(compile(raw,str(SOURCE),"exec"),H)
Drain=H["Drain"];Refused=H["Refused"]

class PrefetchTests(unittest.TestCase):
    def test_exact_mc_download_fits_new_budget(self):
        self.assertGreater(51_627_615,32768*1024)
        self.assertLess(51_627_615,H["MAX_FILE"])
    def test_categories_cross_chunk_boundary(self):
        d=Drain();d.feed(b"unprinted secret /secret/path; File too ");d.feed(b"large and STATUS CODE 502")
        self.assertEqual(d.categories,{"file_size_limit","http_server"})
    def test_category_disambiguation(self):
        d=Drain();d.feed(b"Could not resolve foo; no cached version; PKIX path building failed; read timed out")
        self.assertEqual(d.categories,{"dependency_resolution","offline_cache","tls","network_transport"})
    def test_drain_limit(self):
        d=Drain(limit=5);d.feed(b"12345")
        with self.assertRaises(Refused) as e:d.feed(b"6")
        self.assertEqual(e.exception.category,"log_limit")
    def test_exact_online_and_offline_env(self):
        inp=tuple(Path("/reviewed/"+s) for s in ("gradle","init","module","java","home","cache","tmp"))
        a,env=H["command"]("online",inp);b,env2=H["command"]("offline",inp)
        self.assertEqual(a[-4:],["clean","jar","prepareGround289NearOriginRun","tlcPrefetchRuntimeClasspath"])
        self.assertEqual(b[-4:],["--offline","--no-daemon","prepareGround289NearOriginRun","tlcPrefetchRuntimeClasspath"])
        self.assertEqual(env,env2)
        self.assertEqual(set(env),{"HOME","GRADLE_USER_HOME","JAVA_HOME","PATH","TMPDIR","LANG"})
        self.assertIn("-PtlcGround289BalancedProbe=true",a)
        self.assertIn("-PtlcGround289NearOrigin=true",a)
    def tree(self,sizes,**limits):
        nodes=[SimpleNamespace(name=str(i),stat=lambda follow_symlinks=False,n=n:SimpleNamespace(st_mode=stat.S_IFREG,st_size=n)) for i,n in enumerate(sizes)]
        rootstat=SimpleNamespace(st_mode=stat.S_IFDIR,st_dev=1,st_ino=2)
        @contextlib.contextmanager
        def scan(fd):
            self.assertEqual(fd,100);yield nodes
        with patch.object(H["os"],"scandir",scan),patch.object(H["os"],"open",return_value=100),patch.object(H["os"],"fstat",return_value=rootstat),patch.object(H["os"],"lstat",return_value=rootstat),patch.object(H["os"],"close"):
            return H["tree_budget"](Path("/fake"),**limits)
    def race(self,child_open,child_stat=None):
        rootstat=SimpleNamespace(st_mode=stat.S_IFDIR,st_dev=1,st_ino=2)
        expected=SimpleNamespace(st_mode=stat.S_IFDIR,st_dev=1,st_ino=3)
        seen=[]
        @contextlib.contextmanager
        def scan(fd):
            self.assertEqual(fd,100);yield [SimpleNamespace(name="child",stat=lambda follow_symlinks=False:expected)]
        def opened(path,flags,dir_fd=None):
            seen.append((flags,dir_fd))
            if dir_fd is None:return 100
            if isinstance(child_open,BaseException):raise child_open
            return child_open
        def fstat(fd):return rootstat if fd==100 else child_stat
        with patch.object(H["os"],"scandir",scan),patch.object(H["os"],"open",opened),patch.object(H["os"],"fstat",fstat),patch.object(H["os"],"lstat",return_value=rootstat),patch.object(H["os"],"close"):
            with self.assertRaises(Refused) as e:H["tree_budget"](Path("/fake"))
            self.assertEqual(e.exception.category,"tree_race")
        self.assertEqual(seen[-1][1],100)
        self.assertTrue(seen[-1][0]&os.O_NOFOLLOW)
        self.assertTrue(seen[-1][0]&os.O_DIRECTORY)
    def test_directory_replaced_by_symlink(self):self.race(OSError("ELOOP"))
    def test_directory_replaced_by_other_directory(self):self.race(101,SimpleNamespace(st_mode=stat.S_IFDIR,st_dev=1,st_ino=99))
    def test_tree_budget_positive(self):self.assertEqual(self.tree([51_627_615,1]),(51_627_616,2))
    def test_tree_size_refusal(self):
        with self.assertRaises(Refused) as e:self.tree([8,8],max_tree=15)
        self.assertEqual(e.exception.category,"tree_size")
    def test_tree_entry_refusal(self):
        with self.assertRaises(Refused) as e:self.tree([1,1],max_entries=1)
        self.assertEqual(e.exception.category,"tree_entries")
    def test_file_size_refusal(self):
        with self.assertRaises(Refused) as e:self.tree([H["MAX_FILE"]+1])
        self.assertEqual(e.exception.category,"file_size_budget")
    def child(self,script,changes=None):
        out=io.StringIO();inp=(None,None,Path("/"),None,None,None,None)
        overlays={"command":lambda *_:([sys.executable,"-B","-c",script],{"PATH":"/usr/bin:/bin","LANG":"C.UTF-8"}),"budget":lambda *_:None}
        if changes:overlays.update(changes)
        with patch.dict(H,overlays),contextlib.redirect_stdout(out):
            result=H["execute"]("online",Path("/"),inp)
        return result,out.getvalue()
    def test_actual_synthetic_exit0(self):
        result,output=self.child("print('synthetic private output')")
        self.assertTrue(result);self.assertEqual(output,"")
    def test_actual_synthetic_failure_only_enum(self):
        result,output=self.child("print('File too large /tmp/secret-path');raise SystemExit(7)")
        self.assertFalse(result);self.assertEqual(output,"TLC_GROUND289_BALANCED_PREFLIGHT_FAILURE phase=online reason=gradle_exit categories=file_size_limit exit=7\n")
    def test_actual_synthetic_log_limit(self):
        result,output=self.child("print('x'*2048)",{"Drain":lambda:Drain(limit=1024)})
        self.assertFalse(result);self.assertIn("reason=log_limit",output);self.assertNotIn("x"*20,output)
    def test_group_remaining_after_launcher_and_pipe_exit(self):
        # Linux subreaper confines the harmless orphan to this test process so
        # its dead child can be explicitly reaped even if host PID1 does not.
        import ctypes,re,signal,time
        libc=ctypes.CDLL(None,use_errno=True);old=ctypes.c_int()
        if libc.prctl(37,ctypes.byref(old),0,0,0)!=0 or libc.prctl(36,1,0,0,0)!=0:
            self.skipTest("local child-reaping primitive unavailable")
        pids=[]
        class TrackingDrain(Drain):
            def feed(self,data):
                super().feed(data)
                hits=re.findall(rb"TEST_CHILD_PID=(\d+)",data)
                pids.extend(map(int,hits))
        try:
            code="import subprocess,sys; p=subprocess.Popen([sys.executable,'-B','-c','import time;time.sleep(30)'],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); print('TEST_CHILD_PID='+str(p.pid),flush=True)"
            result,output=self.child(code,{"Drain":TrackingDrain})
            self.assertFalse(result);self.assertIn("process_group_remaining",output)
            self.assertNotIn("TEST_CHILD_PID",output)
            self.assertEqual(len(pids),1)
        finally:
            # Reap only the exact synthetic child, not unrelated host processes.
            for pid in pids:
                until=time.monotonic()+2
                while time.monotonic()<until:
                    try:
                        reaped,_=os.waitpid(pid,os.WNOHANG)
                        if reaped:break
                    except ChildProcessError:break
                    time.sleep(.02)
                else:
                    try:os.kill(pid,signal.SIGKILL);os.waitpid(pid,0)
                    except (ProcessLookupError,ChildProcessError):pass
            libc.prctl(36,old.value,0,0,0)
    def test_actual_synthetic_deadline(self):
        result,output=self.child("import time;time.sleep(2)",{"PHASES":{"online":.1}})
        self.assertFalse(result);self.assertIn("reason=timeout",output)
if __name__=="__main__":unittest.main()
