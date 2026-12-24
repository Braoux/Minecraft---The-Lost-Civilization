"""Portable offline regression of the exact source-only overlay."""
import re
import hashlib
import unittest
from pathlib import Path
from unittest.mock import patch
import ground64_overlay as g

ROOT=Path(__file__).resolve().parents[6]
def cells(raw):
    rows=re.findall(rb'new Cell\((-?\d+),(-?\d+),(-?\d+),"([^"]+)","([^"]+)","([^"]*)"\)',raw)
    out={tuple(map(int,r[:3])):r[3:] for r in rows}
    assert len(out)==len(rows)==53
    return out

class Ground64(unittest.TestCase):
    def test_exact_input_and_output(self):
        before={r:g.exact(ROOT,r) for r in g.PINS}
        selected=g.locked_sources(ROOT)
        self.assertEqual(set(selected),{'GroundPlan.java','GroundWitness.java'})
        self.assertEqual(hashlib.sha256(selected['GroundPlan.java']).hexdigest(),'141aa5285c42e5ef26e13f11c71517a05bf14ea2e9a82b112d1733e720dc5b55')
        self.assertEqual(hashlib.sha256(selected['GroundWitness.java']).hexdigest(),'f36a751a178fcb7de554157b978f866596292af1fea3e08839f43d45eb7999e5')
        self.assertEqual(hashlib.sha256(g.locked_policy(ROOT)).hexdigest(),'7fd856bce260020ee77b18b4c1413875afc1cd65f8fe33fc292cec768da88bf4')
        self.assertEqual(before,{r:g.exact(ROOT,r) for r in g.PINS})
    def test_exact_geometry_delta(self):
        old=cells(g.exact(ROOT,g.BASE_PLAN));new=cells(g.exact(ROOT,g.F_PLAN))
        self.assertEqual(set(old)-set(new),{(0,0,1)})
        self.assertEqual(set(new)-set(old),{(0,1,1)})
        self.assertEqual({p for p in set(old)&set(new) if old[p]!=new[p]},{(1,0,1),(1,1,1)})
        self.assertEqual(old[(0,0,1)],new[(0,1,1)])
        self.assertEqual(old[(1,1,1)],new[(1,0,1)])
        self.assertEqual(new[(1,1,1)],(b'create:large_cogwheel[axis=x]',b'engine_input',b''))
        for p in [(1,3,1),(1,3,0),(1,3,3),(1,0,2),(0,0,-2),(0,0,2),(2,0,-2),(2,0,2)]:
            self.assertEqual(old[p],new[p])
    def test_native_fuel_and_release_only(self):
        p=g.locked_policy(ROOT)
        for token in [b'ENGINE=new BlockPos(0,1,1)',b'lit!=(e.getCurrentBurnTime()>0)',b'speed)!=32f',
                      b'a.getSpeed()!=-2f*speed',b'k.getSpeed()!=(z==2?a.getSpeed():0f)',
                      b'IRotate.StressImpact.isEnabled()',b'&&native64Ready(rig,e)',
                      b'!powered||brakes(rig)&&seatedDriver(p,rig)&&oneCoalEngine(rig)',
                      b'owner.nativePacketHooksReady(kind)',b'owner.motionEnvelopeReady(kind)',
                      b'owner.stockId(kind)',b'list.getOps().getUserList().length!=0']:
            self.assertIn(token,p)
        self.assertNotIn(b'ENGINE=new BlockPos(0,0,1)',p)
        for token in [b'.setSpeed(',b'.setBlock(',b'.setDeltaMovement(',b'.startRiding(',b'.teleport',b'.registerMessage(']:
            self.assertNotIn(token,p)
    def test_exact_old_joint_stays(self):
        self.assertEqual(g.GROUND64_EXPORT,None)
        self.assertFalse(g.GROUND64_REVIEWED)
        for flags in ({},{'active':True},{'schema':4,'source_run':'51602114139'},{'source_run':g.NATIVE_F_RUN}):
            with self.assertRaises(ValueError):g.active_sources(ROOT,**flags)
        with patch.object(g,'GROUND64_EXPORT',{'schema':4}),patch.object(g,'GROUND64_REVIEWED',True):
            with self.assertRaises(ValueError):g.active_sources(ROOT)
    def test_independent_runner_source(self):
        raw=g.locked_runner_source(ROOT)
        compile(raw,g.RUNNER_CANDIDATE,'exec')
        for token in [g.BRANCH.encode(),g.WORKFLOW.encode(),b"e.get('TLC_UNIFIED_GROUND64','')=='yes'",b"export==''",b'return False # independent 64 seed/cold',b'need(_EXPORT_AUTHORITY is None)',b'variant=64rpm old_schema4_export=0',b'run(cold,nonce,java,"cold"'.replace(b'"',b"'"),g.PINS[g.F_PLAN].encode(),g.PINS[g.BASE_PLAN].encode()]:
            self.assertIn(token,raw)
        self.assertNotIn(b'_EXPORT_AUTHORITY=(object()',raw)
    def test_bad_preimages(self):
        for path in g.PINS:
            with patch.dict(g.PINS,{path:'0'*64}):
                with self.assertRaises(ValueError):g.exact(ROOT,path)
        with self.assertRaises(ValueError):g.once(b'x x',b'x',b'y')

if __name__=='__main__':unittest.main()
