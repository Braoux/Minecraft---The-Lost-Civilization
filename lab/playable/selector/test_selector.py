#!/usr/bin/env python3
"""Offline selector checks only; synthetic temporary folders, no process/game launch."""
import hashlib,importlib.util,json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("selector_test",ROOT/"selector.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def meta(b):return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
class Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(prefix="tlc-selector-test-")
  self.root=Path(self.tmp.name).resolve()
  self.src=b"print('never executed')\n";self.pack=b"synthetic pack";self.guide=b"guide"
  self.p={"files":{"launch.py":meta(self.src),"pack.mrpack":meta(self.pack),"README.md":meta(self.guide)},"opaque_local_files":[".env"],"launcher":"launch.py","mrpack":"pack.mrpack","guide":"README.md","id":"synthetic"}
  for n,b in {"launch.py":self.src,"pack.mrpack":self.pack,"README.md":self.guide}.items():(self.root/n).write_bytes(b)
 def tearDown(self):self.tmp.cleanup()
 def test_catalog(self):
  profiles=m.catalog()
  self.assertEqual({p["port"] for p in profiles},{25576,25577,25578,25579,25580,25581,25582,25583,25584})
  self.assertEqual(sum(p["files"] is not None for p in profiles),9)
  ground=next(p for p in profiles if p["id"]=="ground")
  self.assertEqual((ground["launcher"],ground["mrpack"],ground["port"]),("ground-launch.py","tlc-lab-core.mrpack",25579))
  self.assertEqual(len(ground["files"]),12)
  self.assertEqual(ground["archive"]["sha256"],"a03e347e0e730c34b127c2458a5c8be2cf9605b2a7381413ab97bd64db5c1fc5")
  self.assertEqual(ground["files"]["ground-launch.py"]["sha256"],"676f600512f0ef2a68f2d8841a8de024e2a170cf330aa3f096e806b18b675e80")
  self.assertEqual(ground["files"]["tlc-lab-core.mrpack"],next(p for p in profiles if p["id"]=="rail")["files"]["tlc-lab-core.mrpack"])
  train=next(p for p in profiles if p["id"]=="train")
  self.assertEqual((train["launcher"],train["mrpack"],train["port"]),("train-launch.py","tlc-lab-core.mrpack",25580))
  self.assertEqual(len(train["files"]),10)
  self.assertEqual(train["archive"]["sha256"],"6f0f78f0a7160c992e98361b16efbc4c98f0911f9d4970979a2d0eee5db33a7e")
  self.assertEqual(train["files"]["train-launch.py"]["sha256"],"72c3860c35436506e17b6a24144e338c1fa7cc0b028c6a690e52c27ce47370cc")
  self.assertEqual(train["files"]["tlc-lab-core.mrpack"],ground["files"]["tlc-lab-core.mrpack"])
  crew=next(p for p in profiles if p["id"]=="crew120")
  self.assertEqual((crew["launcher"],crew["mrpack"],crew["port"]),("crew120-launch.py","tlc-lab-core.mrpack",25584))
  self.assertEqual(len(crew["files"]),10)
  self.assertEqual(crew["archive"]["sha256"],"9d8ebaa6c3044338161bf8821daa28c1ec6d5f5ffcb7655503ca50efad48ea77")
  self.assertEqual(crew["files"]["crew120-launch.py"]["sha256"],"7674b181593563a3188e83d0902c49d0ff751853f86b8425837659bd739cf99b")
  self.assertEqual(crew["files"]["tlc-lab-core.mrpack"],ground["files"]["tlc-lab-core.mrpack"])
  sub=next(p for p in profiles if p["id"]=="sub415")
  self.assertEqual((sub["launcher"],sub["mrpack"],sub["port"]),("sub415-launch.py","tlc-sub415.mrpack",25583))
  self.assertEqual(len(sub["files"]),13)
  self.assertEqual(sub["archive"]["sha256"],"9db9b9411a8499d6415da2dc23ce94b904fd654f73fe7d56c49cfd5df6fa3f48")
  self.assertEqual(sub["files"]["sub415-launch.py"]["sha256"],"a51803bc27ed21175149700e04b00efa0c20b89cfc1e4aa435bde3ab5dd42d33")
  self.assertEqual(sub["files"]["tlc-sub415.mrpack"],next(p for p in profiles if p["id"]=="naval")["files"]["tlc-naval294.mrpack"])
  space=next(p for p in profiles if p["id"]=="adastra-stock")
  self.assertEqual((space["launcher"],space["mrpack"],space["port"]),("adastra-launch.py","tlc-ad-astra-stock.mrpack",25582))
  self.assertEqual(len(space["files"]),12)
  self.assertEqual(space["archive"],{"name":"TLC-Labo-Spatial-Ad-Astra-0.1.0.zip","bytes":334195,"sha256":"17cb7d192e719b8a0b0a113262fa3267c3c9d41c1f3d2a48c6676c61ca5ee09b"})
  self.assertEqual(space["files"]["adastra-launch.py"]["sha256"],"a2781dcd09e6d8cd77911b4493c99e3a8c0b8adfb59a01783d58e49b2dce7324")
  self.assertEqual(space["files"]["PACKAGE-MANIFEST.json"]["sha256"],"d5bd16a5f64dc7a680f3dd63e9c24f0929eca8bc668b7eda134c17dfd9879e73")
 def test_paths(self):
  for n in ("../a","a/../b","a//b","a\\b","/x","C:/x","a/CON.txt","a.","foo:bar","a/.."):
   with self.assertRaises(m.Refused):m.safe_rel(n)
  self.assertEqual(str(m.safe_rel("lab/playable/launch.py")),"lab/playable/launch.py")
 def test_exact_package(self):self.assertEqual(m.verify(self.root,self.p),self.root)
 def test_opaque_no_read(self):
  (self.root/".env").write_bytes(b"SYNTHETIC_NOT_REAL_SECRET")
  original=m.read_known
  with patch.object(m,"read_known",side_effect=lambda p,*args:(self.assertNotEqual(p.name,".env"),original(p,*args))[1]):
   self.assertEqual(m.verify(self.root,self.p),self.root)
 def test_missing(self):
  (self.root/"pack.mrpack").unlink()
  with self.assertRaises(m.Refused):m.verify(self.root,self.p)
 def test_modified(self):
  (self.root/"launch.py").write_bytes(self.src[:-1]+b"x")
  with self.assertRaises(m.Refused):m.verify(self.root,self.p)
 def test_foreign_file(self):
  (self.root/"hashlib.py").write_bytes(b"synthetic")
  with self.assertRaises(m.Refused):m.verify(self.root,self.p)
 def test_symlink(self):
  try:(self.root/"extra").symlink_to(self.root/"launch.py")
  except OSError:self.skipTest("symlink unavailable")
  with self.assertRaises(m.Refused):m.verify(self.root,self.p)
 def test_hardlink(self):
  try:os.link(self.root/"launch.py",self.root/"extra.py")
  except OSError:self.skipTest("hardlink unavailable")
  with self.assertRaises(m.Refused):m.verify(self.root,self.p)
 def test_argv_not_launch(self):
  for action in ("start","stop"):
   args,cwd=m.argv(self.root,self.p,action)
   self.assertEqual(args[1:],["-I","-B",str(self.root/"launch.py"),action])
   self.assertEqual(cwd,self.root)
  with self.assertRaises(m.Refused):m.argv(self.root,self.p,"reset")
  with self.assertRaises(m.Refused):m.verify(self.root,{"files":None})
 def test_fixed_bundle_folder(self):
  with tempfile.TemporaryDirectory(prefix="tlc-bundle-model-") as tmp:
   base=Path(tmp).resolve();lab=base/"labs"/"synthetic";lab.mkdir(parents=True)
   for n,b in {"launch.py":self.src,"pack.mrpack":self.pack,"README.md":self.guide}.items():(lab/n).write_bytes(b)
   self.assertEqual(m.bundled_folder(base,self.p),lab)
   with patch.object(m.subprocess,"Popen") as popen:
    self.assertEqual(m.select_folder(base,self.p,None),(lab,"Dossier groupé"))
    self.assertEqual(m.select_folder(base,self.p,str(self.root)),(self.root,"Dossier choisi"))
    self.assertEqual(m.select_folder(base,self.p,str(base/"absent")),(lab,"Dossier groupé"))
    popen.assert_not_called()
   (lab/"launch.py").write_bytes(b"foreign")
   self.assertEqual(m.select_folder(base,self.p,None),(None,"Dossier divergent / incomplet"))
 def test_no_disk_scan(self):
  self.assertIsNone(m.bundled_folder(self.root,self.p))
  with self.assertRaises(m.Refused):m.bundled_folder(self.root,{**self.p,"id":"../escape"})
 def test_bundled_link_refused(self):
  with tempfile.TemporaryDirectory(prefix="tlc-bundle-model-") as tmp:
   base=Path(tmp).resolve()
   try:(base/"labs").symlink_to(self.root,target_is_directory=True)
   except OSError:self.skipTest("symlink unavailable")
   self.assertEqual(m.select_folder(base,self.p,None),(None,"Dossier divergent / incomplet"))
 def test_report_wrapper_pins(self):
  for name,pin in [('session_report.py',m.REPORTER_SHA),('report_receipt.py',m.RECEIPT_SHA)]:
   self.assertEqual(hashlib.sha256((ROOT/name).read_bytes()).hexdigest(),pin)
  if os.name=='nt':
   p=next(x for x in m.catalog() if x['id']=='create')
   with patch.object(m.subprocess,'Popen') as launch:
    m.launch(self.root,p,'start')
    args=launch.call_args.args[0];self.assertEqual(args[1:4],['-I','-B',str(ROOT/'session_report.py')]);self.assertEqual(args[4:6],['create','start']);self.assertFalse(launch.call_args.kwargs['shell'])
 def test_no_launch_by_import(self):
  with patch.object(m.subprocess,"Popen") as popen:
   m.verify(self.root,self.p);m.argv(self.root,self.p,"start");popen.assert_not_called()
if __name__=="__main__":unittest.main()
