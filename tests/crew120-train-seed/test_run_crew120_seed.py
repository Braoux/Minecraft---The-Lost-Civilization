#!/usr/bin/env python3
"""Offline marker parser only, no server, actor or motion proof."""
import unittest
import run_crew120_seed as r
def log(mode,bonus=1):
    phases=["LOAD","GRAPH","STATIONS","ASSEMBLY","VERIFY_IDLE"] if mode=="build" else ["LOAD","VERIFY_IDLE"]
    lines=["TLC_CREW120_NAMESPACE_LOOPBACK_ONLY"]+["TLC_CREW120_STAGE "+p for p in phases]
    if mode=="probe":
        lines.append("TLC_CREW120_PROBE_NATIVE fuel_consumed=1 cargo_transferred=1 powered_speed_bonus="+str(bonus)+" actors=0 movement=0")
    lines+=["TLC_CREW120_"+mode.upper()+"_PASS players=0 parked=1 track=128 carriage_blocks=25 seats=4 controls=2 stations=3 mounted_barrels=2 tickets=0","Stopping server","ThreadedAnvilChunkStorage: All dimensions are saved"]
    return ("\n".join(lines)+"\n").encode()
class Test(unittest.TestCase):
    def test_exact(self):
        for mode in ("build","verify","probe"):
            self.assertTrue(r.parse(log(mode),mode))
        self.assertTrue(r.parse(log("probe",0),"probe"))
    def test_abort(self):
        raw=log("probe")
        for a,b in [(b"fuel_consumed=1",b"fuel_consumed=0"),(b"cargo_transferred=1",b"cargo_transferred=0"),(b"actors=0",b"actors=1"),(b"movement=0",b"movement=1"),(b"stations=3",b"stations=2"),(b"Stopping server",b"Stopping server\nStopping server"),(b"All dimensions are saved",b"Other"),(b"powered_speed_bonus=1",b"powered_speed_bonus=2")]:
            with self.assertRaises(r.Refused):r.parse(raw.replace(a,b),"probe")
        with self.assertRaises(r.Refused):r.parse(raw+b"joined the game\n","probe")
        with self.assertRaises(r.Refused):r.parse(raw,"verify")
if __name__=="__main__":unittest.main()
