"""Pure tests for receipt structure, no render/game/GPU."""
import json,unittest
from pathlib import Path
from visual_receipt import load_reference,validate,Refused
REF=load_reference(Path(__file__).with_name("visual-lab-reference.json").read_bytes())
def fixture(ident="rail-moving"):
    r=REF[ident]
    return dict(scenario=ident,archive_sha256=r["archive_sha256"],mrpack_sha256=r["mrpack_sha256"],gpu="unknown",resolution=None,shaders="unknown",conditions={k:False for k in set(r["prerequisites"].values())},checks={k:"NT" for k in r["visible"]},fps_instant=None,capture_count=0)
class Tests(unittest.TestCase):
    def bad(self,change,ident="rail-moving"):
        r=fixture(ident);change(r)
        with self.assertRaises(Refused):validate(r,REF)
    def test_all_reference_cases(self):
        for ident in REF:self.assertEqual(validate(fixture(ident),REF)["form"],"VALID_ONLY")
    def test_not_moving_nt(self):
        self.bad(lambda r:r["checks"].update({"géométrie_mobile_visible":"OK"}))
    def test_move_observation_stays_form_only(self):
        r=fixture();r["conditions"]["native_movement_observed"]=True;r["checks"]["géométrie_mobile_visible"]="OK";self.assertEqual(validate(r,REF)["form"],"VALID_ONLY")
    def test_no_dry_cabin_claim(self):
        self.bad(lambda r:r["checks"].update({"intérieur_sec_si_prouvé":"KO"}),"water-submarine")
    def test_wrong_profile(self):
        self.bad(lambda r:r.update(archive_sha256="0"*64))
    def test_no_fps_average_fabrication(self):
        self.bad(lambda r:r.update(fps_average=60))
    def test_no_1percent_low(self):
        self.bad(lambda r:r.update(one_percent_low=45))
    def test_instant_only(self):
        r=fixture();r["fps_instant"]=42;self.assertEqual(validate(r,REF)["fps_instant"],42)
    def test_bool_fps(self):
        self.bad(lambda r:r.update(fps_instant=True))
    def test_no_unrecognized_personal_fields(self):
        self.bad(lambda r:r.update(player_name="SYNTHETIC"))
    def test_no_qualifier(self):
        self.bad(lambda r:r.update(qualified=True))
    def test_no_arbitrary_shaders_claim(self):
        self.bad(lambda r:r.update(shaders="seems fine"))
if __name__=="__main__":unittest.main()
