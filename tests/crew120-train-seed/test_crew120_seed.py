#!/usr/bin/env python3
"""Crew120 offline geometry and evidence contract: no game, actors or authority."""
from dataclasses import dataclass
from pathlib import Path
import unittest
SOURCE=Path(__file__).parent/"src/main/java/fr/tlc/crew120/TrainCrew120Seed.java"
ROLES=("driver","engineer","navigator","cargo")
def geometry():
    track={(x,0,0) for x in range(-32,96)}
    body={(1,1,0),(5,1,0)}|{(x,2,z) for x in range(1,6) for z in range(-1,2)}
    controls={(2,3,0),(5,3,0)}
    seats={(3,3,-1),(4,3,-1),(3,3,1),(4,3,1)}
    barrels={(1,3,-1),(1,3,1)}
    station={(x,0,4) for x in (-24,0,64)}
    platform={(x,0,6) for x in (-24,0,2,64)}
    for base in (-24,0,64):
        lo,hi=(-2,8) if base==0 else (base-8,base+2)
        for x in range(lo,hi+1):
            platform|={(x,2,z) for z in (2,3)}
            platform|={(x,y,3) for y in range(2)}
            platform.add((x,0,5))
            platform|={(x,y,4) for y in range(2)}
        platform-={(base,0,4),(base,1,4)}
        platform.add((lo,3,3))
    return track,body,controls,seats,barrels,station,platform
@dataclass(frozen=True)
class Evidence:
    # Each bool stands for independently observed native/actor evidence.
    # This record alone is not authority, authentication or runtime proof.
    roles: tuple
    same_train: bool=True
    all_boarded: bool=True
    pilot_moved: bool=True
    real_control_actor: bool=True
    fuel_debit_and_native_burn: bool=True
    fuel_actor: bool=True
    selected: str="B"
    actual_arrival: str="B"
    route_actor: bool=True
    cargo_debit_credit: bool=True
    cargo_actor: bool=True
    stopped_return: bool=True
    test_or_simulation: bool=False
def complete(e):
    if type(e) is not Evidence or len(e.roles)!=4:return False
    if tuple(role for role,_ in e.roles)!=ROLES:return False
    ids=[actor for _,actor in e.roles]
    if any(type(x) is not str or not x for x in ids) or len(set(ids))!=4:return False
    return (e.selected in ("B","C") and e.actual_arrival==e.selected and not e.test_or_simulation and
            all(x is True for x in (e.same_train,e.all_boarded,e.pilot_moved,e.real_control_actor,
               e.fuel_debit_and_native_burn,e.fuel_actor,e.route_actor,e.cargo_debit_credit,e.cargo_actor,e.stopped_return)))
class Test(unittest.TestCase):
    def test_geometry(self):
        track,body,controls,seats,barrels,station,platform=geometry()
        pieces=(track,body,controls,seats,barrels,station,platform)
        self.assertEqual(len(track),128);self.assertEqual(len(body|controls|seats|barrels),25)
        self.assertEqual(len(seats),4);self.assertEqual(len(barrels),2);self.assertEqual(len(station),3)
        self.assertEqual(sum(map(len,pieces)),len(set.union(*pieces)))
        self.assertTrue(all(-32<=x<=95 and 0<=y<=7 and -8<=z<=7 for x,y,z in set.union(*pieces)))
        self.assertTrue(all((x,2,z) in body for x,y,z in controls|seats|barrels))
        self.assertLessEqual({(x>>4,z>>4) for x,y,z in set.union(*pieces)}, {(x,z) for x in range(-2,6) for z in (-1,0)})
        self.assertEqual({x>>4 for x,y,z in track},set(range(-2,6)))
    def test_layout_source_anchors(self):
        s=SOURCE.read_text()
        for v in ('CARRIAGE.size()==25','cc.getSeats().size()==4','cc.getBlocks().size()==25','cc.getStorage()==t.carriages.get(0).storage','t.burnFuel()','fuel_consumed=1 cargo_transferred=1','actors=0 movement=0','!MODE.equals("build")','MODE.equals("probe")','TLC_CREW120_','tlc.qa.crew120','t.fuelTicks>0'):
            self.assertIn(v,s)
        self.assertNotIn("tlc_train290_seed",s)
        self.assertNotIn("FakePlayer",s)
        self.assertNotIn("setDeltaMovement",s)
        self.assertNotIn("teleportTo",s)
    def test_all_roles_ablate(self):
        import dataclasses
        base=Evidence(tuple(zip(ROLES,("one","two","three","four"))))
        self.assertTrue(complete(base))
        for field in ("same_train","all_boarded","pilot_moved","real_control_actor","fuel_debit_and_native_burn","fuel_actor","route_actor","cargo_debit_credit","cargo_actor","stopped_return"):
            self.assertFalse(complete(dataclasses.replace(base,**{field:False})),field)
        self.assertFalse(complete(dataclasses.replace(base,test_or_simulation=True)))
        self.assertFalse(complete(dataclasses.replace(base,actual_arrival="C")))
        self.assertFalse(complete(dataclasses.replace(base,roles=tuple(zip(ROLES,("one","one","three","four"))))))
        self.assertTrue(complete(dataclasses.replace(base,selected="C",actual_arrival="C")))
    def test_no_invented_movement(self):
        self.assertFalse(complete(Evidence(tuple(zip(ROLES,("a","b","c","d"))),pilot_moved=False,test_or_simulation=True)))
if __name__=="__main__":unittest.main()
