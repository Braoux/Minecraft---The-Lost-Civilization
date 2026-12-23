"""Pure parser/archive gate tests. Synthetic bytes are not a game world."""
import unittest,io,zipfile,json,zlib
from pathlib import Path
from civilair_seed_gate import parse,markers,P,proof,allowed_world,verify_world,without_root_lock,build_archive,MAX_LOG,WORLD,HOST_NAME,LOCK_SHA,sha
ROOT=Path(__file__).parent
N="a"*32;A="11111111-1111-4111-8111-111111111111";B="22222222-2222-4222-8222-222222222222"
SEED=f"TLC_CIVILAIR_SEED_V1\n{N}\n{A}\n{B}\n".encode()
COLD=f"TLC_CIVILAIR_COLD_PASS_V1\n{N}\n{A}\n{B}\n".encode()
ATT=f"TLC_CIVILAIR_ONE_ATTEMPT_V1\n{N}\n".encode()
def log(mode):
    return ("\n".join([markers(mode)[0],*[f"[Server thread/INFO] [STDOUT/]: [fr.tlc.playlab.CivilAirFallbackHost:1]: {m}" for m in markers(mode)[1:]],"Stopping server","All dimensions are saved"])+"\n").encode()
def host():
    x=io.BytesIO()
    with zipfile.ZipFile(x,"w") as z:
        prefix="fr/tlc/playlab/CivilAirFallbackHost"
        for n in [prefix+".class",prefix+"$Spec.class",prefix+"$Mode.class",prefix+"$Phase.class","META-INF/neoforge.mods.toml"]:z.writestr(n,b"synthetic")
    return x.getvalue()
def mca():
    b=bytearray(3*4096);b[:4]=bytes((0,0,2,1));b[8192:8196]=(5).to_bytes(4,"big");b[8196]=3;b[8197:8201]=bytes.fromhex("0a000000")
    return bytes(b)
def world():return {"level.dat":b"synthetic","region/r.0.0.mca":mca(),"entities/r.0.0.mca":mca()}
def snapshot():return {**world(),"session.lock":bytes.fromhex("e29883")}
class Tests(unittest.TestCase):
 def test_seed(self):self.assertEqual(parse(log("SEED"),0,"SEED"),(True,"PASS",4))
 def test_cold(self):self.assertTrue(parse(log("COLD"),0,"COLD")[0])
 def test_wrong_mode(self):self.assertFalse(parse(log("SEED"),0,"COLD")[0])
 def test_duplicate(self):self.assertFalse(parse(log("SEED")+markers("SEED")[-1].encode(),0,"SEED")[0])
 def test_no_save(self):self.assertFalse(parse(log("SEED").replace(b"All dimensions are saved",b""),0,"SEED")[0])
 def test_duplicate_save(self):self.assertFalse(parse(log("SEED")+b"All dimensions are saved\n",0,"SEED")[0])
 def test_duplicate_stop(self):self.assertFalse(parse(log("SEED")+b"Stopping server\n",0,"SEED")[0])
 def test_prior_save(self):self.assertTrue(parse(b"All dimensions are saved\n"+log("SEED"),0,"SEED")[0])
 def test_player(self):self.assertFalse(parse(log("COLD")+b"Player joined the game\n",0,"COLD")[0])
 def test_nonzero(self):self.assertFalse(parse(log("SEED"),1,"SEED")[0])
 def test_log_bound(self):self.assertFalse(parse(b"x"*(MAX_LOG+1),0,"SEED")[0])
 def test_canonical_uuid(self):self.assertEqual(proof(SEED,COLD,ATT,N),[A,B])
 def test_foreign_cold(self):
  with self.assertRaises(ValueError):proof(SEED,COLD.replace(B.encode(),A.encode()),ATT,N)
 def test_bad_attempt(self):
  with self.assertRaises(ValueError):proof(SEED,COLD,b"other",N)
 def test_path(self):
  for n in ["../x","region/r.2.0.mca","playerdata/x.dat","DIM-1/data/secret.dat","session.lock","serverconfig/unknown.toml","data/other.dat","datapacks/foo.zip","sublevels/page","REGION/r.0.0.mca"]:self.assertFalse(allowed_world(n),n)
 def test_world(self):self.assertEqual(len(verify_world(world())),3)
 def test_unknown_world(self):
  w=world();w["data/unknown.dat"]=b"x"
  with self.assertRaises(ValueError):verify_world(w)
 def test_config_notice(self):
  w=world();w["serverconfig/readme.txt"]=b"fake"
  with self.assertRaises(ValueError):verify_world(w)
 def test_missing_entity(self):
  w=world();del w["entities/r.0.0.mca"]
  with self.assertRaises(ValueError):verify_world(w)
 def test_synthetic_archive_as_parser_only(self):
  args=(snapshot(),host(),(ROOT/"modrinth.index.json").read_bytes(),SEED,COLD,ATT,N,"b"*40,log("SEED"),log("COLD"),0,0)
  a=build_archive(*args);self.assertEqual(a,build_archive(*args))
  with zipfile.ZipFile(io.BytesIO(a)) as z:
   self.assertIsNone(z.testzip());self.assertNotIn(WORLD+"/session.lock",z.namelist())
   m=json.loads(z.read("CIVILAIR-PROVENANCE.json"));self.assertFalse(m["player_release"]);self.assertFalse(m["gameplay"]);self.assertEqual(m["source_root_lock_sha256"],LOCK_SHA)
 def test_archive_failed_log(self):
  with self.assertRaises(ValueError):build_archive(snapshot(),host(),(ROOT/"modrinth.index.json").read_bytes(),SEED,COLD,ATT,N,"b"*40,b"",log("COLD"),0,0)
 def test_zero_entity_poi(self):
  w=world();w["entities/r.-1.0.mca"]=b"";w["poi/r.0.-1.mca"]=b""
  self.assertEqual(len(verify_world(w)),5)
 def test_zero_terrain(self):
  w=world();w["region/r.0.-1.mca"]=b""
  with self.assertRaises(ValueError):verify_world(w)
 def test_zero_unknown_dat(self):
  w=world();w["data/raids.dat"]=b""
  with self.assertRaises(ValueError):verify_world(w)
 def test_nonzero_truncated_entity(self):
  w=world();w["entities/r.0.-1.mca"]=b"x"
  with self.assertRaises(ValueError):verify_world(w)
 def test_nonzero_partial_sector(self):
  w=world();w["poi/r.0.-1.mca"]=mca()+b"x"
  with self.assertRaises(ValueError):verify_world(w)
 def test_sector_extent(self):
  w=world();b=bytearray(mca());b[:4]=bytes((0,0,3,1));w["entities/r.0.-1.mca"]=bytes(b)
  with self.assertRaises(ValueError):verify_world(w)
 def test_sector_overlap(self):
  w=world();b=bytearray(mca());b[4:8]=b[:4];w["entities/r.0.-1.mca"]=bytes(b)
  with self.assertRaises(ValueError):verify_world(w)
 def test_record_truncated(self):
  w=world();b=bytearray(mca());b[8192:8196]=(4096).to_bytes(4,"big");w["entities/r.0.-1.mca"]=bytes(b)
  with self.assertRaises(ValueError):verify_world(w)
 def test_deflate_record(self):
  w=world();b=bytearray(mca());p=zlib.compress(bytes.fromhex("0a000000"));b[8192:8196]=(1+len(p)).to_bytes(4,"big");b[8196]=2;b[8197:8197+len(p)]=p;w["entities/r.0.-1.mca"]=bytes(b);self.assertEqual(len(verify_world(w)),4)
 def test_truncated_deflate(self):
  w=world();b=bytearray(mca());p=zlib.compress(bytes.fromhex("0a000000"))[:-2];b[8192:8196]=(1+len(p)).to_bytes(4,"big");b[8196]=2;b[8197:8197+len(p)]=p;w["entities/r.0.-1.mca"]=bytes(b)
  with self.assertRaises(ValueError):verify_world(w)
 def test_external_record(self):
  w=world();b=bytearray(mca());b[8196]=130;w["entities/r.0.-1.mca"]=bytes(b)
  with self.assertRaises(ValueError):verify_world(w)
 def test_lock_exact(self):
  files=snapshot();self.assertEqual(sha(files["session.lock"]),LOCK_SHA)
  self.assertEqual(without_root_lock(files),world());self.assertIn("session.lock",files)
 def test_missing_lock(self):
  with self.assertRaises(ValueError):without_root_lock(world())
 def test_bad_lock(self):
  w=snapshot();w["session.lock"]=b"bad"
  with self.assertRaises(ValueError):without_root_lock(w)
 def test_nested_lock_refused(self):
  w=snapshot();w["data/session.lock"]=w["session.lock"]
  with self.assertRaises(ValueError):without_root_lock(w)
 def test_case_lock_refused(self):
  w=snapshot();w["Session.Lock"]=w["session.lock"]
  with self.assertRaises(ValueError):without_root_lock(w)
 def test_no_root_entity_records(self):
  w=world();w["entities/r.0.0.mca"]=b""
  with self.assertRaises(ValueError):verify_world(w)
if __name__=="__main__":unittest.main()
