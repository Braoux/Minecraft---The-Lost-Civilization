#!/usr/bin/env python3
"""Source and synthetic log tests only; does not launch NeoForge or fetch mods."""
import base64,hashlib,io,json,re,unittest,zipfile
from pathlib import Path
import seed_only as native
from compile_only import PROFILE,FIXTURE,P,SOURCES
class Tests(unittest.TestCase):
    def test_profile(self):
        p=json.loads(PROFILE.read_bytes());self.assertEqual((p["minecraft"],p["neoforge"],p["java"]),("1.21.1","21.1.268",21))
        f=p["files"];self.assertEqual(len(f),4);self.assertEqual({a["native_id"] for a in f},{"ad_astra","common_storage_lib","resourcefullib","resourcefulconfig"})
        for a in f:
            self.assertEqual(a["env"],{"client":"required","server":"required"});self.assertRegex(a["sha256"],r"^[a-f0-9]{64}$")
            for h,n in (("sha1",40),("sha512",128)):self.assertRegex(a["hashes"][h],rf"^[a-f0-9]{{{n}}}$")
            self.assertTrue(a["downloads"][0].endswith(a["path"][5:]))
        raw=base64.b64decode((P/"tlc-ad-astra-stock.mrpack.base64").read_bytes().strip(),validate=True)
        self.assertEqual(hashlib.sha256(raw).hexdigest(),"12a4baa317f9cc9039dbf1ed2bb2bbceea14a3f63957d757cbcd2a5c055660f0")
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            self.assertEqual(z.namelist(),["modrinth.index.json"]);self.assertIsNone(z.testzip());m=json.loads(z.read("modrinth.index.json"))
        self.assertEqual(m["dependencies"],{"minecraft":"1.21.1","neoforge":"21.1.268"})
        self.assertEqual(m["files"],[{k:a[k] for k in ("path","fileSize","hashes","env","downloads")} for a in f])
    def test_fixture(self):
        j=json.loads(FIXTURE.read_bytes());b=j["pad_relative"];self.assertEqual(len(b),9)
        self.assertEqual({(x["dx"],x["dy"],x["dz"]) for x in b},{(x,0,z)for x in(-1,0,1)for z in(-1,0,1)})
        self.assertTrue(all("powered=false,waterlogged=false" in x["state"] for x in b));self.assertEqual(j["port"],25582)
        s=SOURCES[1].read_text();self.assertNotRegex(s,r"\.(?:initiateLaunchSequence|launch|setDeltaMovement|startRiding|teleportTo)\s*\(")
    @staticmethod
    def log(mode):
        return ["TLC_ADASTRA_NAMESPACE_LOOPBACK_ONLY",f"TLC_ADASTRA_{mode}_ARMED tickets=4 players=0",
            "TLC_ADASTRA_SEED_BODY_PASS pad=9 tank=1 signs=2" if mode=="SEED" else "TLC_ADASTRA_COLD_BODY_PASS pad=9 tank=1 signs=2 same_uuid=1",
            "TLC_ADASTRA_SEED_PASS samples=21 players=0 launch=0" if mode=="SEED" else "TLC_ADASTRA_COLD_PASS samples=21 same_uuid=1 players=0 launch=0",
            "Stopping server","All dimensions are saved"]
    def runlog(self,lines,mode="SEED",exit=0):return native.parse(("\n".join(lines)+"\n").encode(),exit,mode)[0]
    def test_seed(self):self.assertTrue(self.runlog(self.log("SEED")))
    def test_cold(self):self.assertTrue(self.runlog(self.log("COLD"),"COLD"))
    def test_wrong_mode(self):self.assertFalse(self.runlog(self.log("COLD")))
    def test_missing_save(self):self.assertFalse(self.runlog(self.log("SEED")[:-1]))
    def test_wrong_exit(self):self.assertFalse(self.runlog(self.log("SEED"),exit=1))
    def test_player(self):self.assertFalse(self.runlog(self.log("SEED")+["Test joined the game"]))
    def test_launch(self):self.assertFalse(self.runlog([x.replace("launch=0","launch=1") for x in self.log("SEED")]))
    def test_wrong_count(self):self.assertFalse(self.runlog([x.replace("samples=21","samples=20") for x in self.log("SEED")]))
    def test_duplicate(self):self.assertFalse(self.runlog(self.log("SEED")+self.log("SEED")))
    def test_missing_cold_identity(self):self.assertFalse(self.runlog([x.replace("same_uuid=1","same_uuid=0") for x in self.log("COLD")],"COLD"))
    def test_exact_refusal(self):
        raw=b"TLC_ADASTRA_NAMESPACE_LOOPBACK_ONLY\nTLC_ADASTRA_COLD_ARMED tickets=4 players=0\nTLC_ADASTRA_STOCK_REFUSED stage=cold_park gate=tank_amount\n"
        self.assertEqual(native.parse(raw,0,"COLD"),(False,"host",["TLC_ADASTRA_STOCK_REFUSED stage=cold_park gate=tank_amount"]))
    def test_nonzero_exact_refusal_is_failure_only(self):
        raw=b"TLC_ADASTRA_STOCK_REFUSED stage=cold_park gate=tank_amount\n"
        self.assertEqual(native.parse(raw,1,"COLD"),(False,"host",["TLC_ADASTRA_STOCK_REFUSED stage=cold_park gate=tank_amount"]))
    def test_unknown_refusal_no_raw(self):
        raw=b"TLC_ADASTRA_STOCK_REFUSED stage=cold_park gate=secret\n"
        self.assertEqual(native.parse(raw,0,"COLD")[2],[])
if __name__=="__main__":unittest.main()
