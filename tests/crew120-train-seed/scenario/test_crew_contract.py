"""Synthetic model ablations only. No server, player or game action."""
from copy import deepcopy
import unittest
from crew_contract import evaluate

def fixture():
    roles={"driver":"SYNTHETIC_1","engineer":"SYNTHETIC_2","navigation":"SYNTHETIC_3","cargo":"SYNTHETIC_4"}
    train="SYNTHETIC_TRAIN"
    legs=[]
    for i,(a,b) in enumerate(zip("ABCA","BCAA")):
        if i==3:break
        legs.append(dict(train=train,selected=b,selected_by=roles["navigation"],controlled_by=roles["driver"],
            native_movement=True,native_parked=True,authenticated_observation=True,continuous_boarding_observation=True,
            aboard=list(roles.values()),depart_tick=10+i*20,arrive_tick=20+i*20,**{"from":a,"to":b}))
    def cargo(station,tick,before,after,qty):
        return dict(station=station,train=train,actor=roles["cargo"],authenticated_observation=True,native_transfer=True,tick=tick,
            mounted_before=before,mounted_after=after,depot_before=0,depot_after=qty,item="minecraft:iron_ingot")
    return dict(scope="synthetic_design_model",mode="team",roles=roles,train=train,legs=legs,
        deliveries=[cargo("B",25,3,2,1),cargo("C",45,2,0,2)],
        final=dict(train=train,station="A",native_parked=True,native_inventory_observation=True,tick=60,
            mounted_iron=0,depot_delta={"A":0,"B":1,"C":2}),
        fuel=dict(actor=roles["engineer"],train=train,station="A",item="minecraft:coal",authenticated_observation=True,
            native_transfer=True,native_consumption=True,load_tick=5,consume_tick=12,quay_before=2,quay_after=1,
            mounted_before=0,mounted_after_load=1,mounted_after_consume=0))

class Contract(unittest.TestCase):
    def assertRefused(self,change):
        r=fixture();change(r);self.assertEqual(evaluate(r),"MODEL_REFUSED")
    def test_match_not_runtime_credit(self):
        self.assertEqual(evaluate(fixture()),"MODEL_MATCH")
    def test_real_scope_refused(self):
        self.assertRefused(lambda r:r.update(scope="production"))
    def test_individual_never_team(self):
        r=fixture();r["mode"]="individual";self.assertEqual(evaluate(r),"DIAGNOSTIC_ONLY")
    def test_duplicate_roles(self):
        self.assertRefused(lambda r:r["roles"].update(engineer=r["roles"]["driver"]))
    def test_missing_rider(self):
        self.assertRefused(lambda r:r["legs"][1]["aboard"].pop())
    def test_noncontinuous_boarding(self):
        self.assertRefused(lambda r:r["legs"][1].update(continuous_boarding_observation=False))
    def test_no_native_movement(self):
        self.assertRefused(lambda r:r["legs"][0].update(native_movement=False))
    def test_no_auth_bit(self):
        self.assertRefused(lambda r:r["legs"][0].update(authenticated_observation=False))
    def test_a_witness_not_delivery(self):
        self.assertRefused(lambda r:r["deliveries"][0].update(station="A"))
    def test_wrong_nav(self):
        self.assertRefused(lambda r:r["legs"][0].update(selected="C"))
    def test_wrong_qty(self):
        self.assertRefused(lambda r:r["deliveries"][0].update(depot_after=2))
    def test_duplication(self):
        self.assertRefused(lambda r:r["deliveries"][0].update(mounted_after=3))
    def test_noninteger_bool(self):
        self.assertRefused(lambda r:r["deliveries"][0].update(depot_after=True))
    def test_no_return(self):
        self.assertRefused(lambda r:r["legs"].pop())
    def test_fake_return_parked(self):
        self.assertRefused(lambda r:r["final"].update(native_parked=False))
    def test_final_inventory_diverged(self):
        self.assertRefused(lambda r:r["final"]["depot_delta"].update(A=1))
    def test_delivery_on_wrong_tick(self):
        self.assertRefused(lambda r:r["deliveries"][0].update(tick=40))
    def test_cross_train(self):
        self.assertRefused(lambda r:r["legs"][1].update(train="OTHER"))
    def test_fuel_no_team_evidence_not_motion_gate(self):
        r=fixture();r["fuel"]["native_consumption"]=False;self.assertEqual(evaluate(r),"MODEL_REFUSED")
        r["mode"]="individual";self.assertEqual(evaluate(r),"DIAGNOSTIC_ONLY")
    def test_missing_fields(self):
        self.assertRefused(lambda r:r.pop("fuel"))
    def test_unauthenticated_cargo(self):
        self.assertRefused(lambda r:r["deliveries"][1].update(authenticated_observation=False))
    def test_reverse_station_order(self):
        r=fixture();r["legs"][0].update(to="C",selected="C");r["legs"][1].update(**{"from":"C","to":"B","selected":"B"});r["legs"][2].update(**{"from":"B"})
        r["deliveries"][0].update(station="C",mounted_before=3,mounted_after=1,depot_after=2)
        r["deliveries"][1].update(station="B",mounted_before=1,mounted_after=0,depot_after=1)
        self.assertEqual(evaluate(r),"MODEL_MATCH")
if __name__=="__main__":unittest.main()
