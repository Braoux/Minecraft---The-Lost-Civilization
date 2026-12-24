"""Pure plan/protocol tests. No Minecraft runtime, networking or actor."""
import hashlib,sys,unittest
from pathlib import Path
import run_train_habitable as r
B=Path(__file__).resolve().parent
class Contract(unittest.TestCase):
 def test_source_pins(self):
    self.assertFalse(r.ARMED)
    self.assertEqual(len([n for n in r.PINS if n.endswith('.java')]),3)
    for n,h in r.PINS.items():self.assertEqual(hashlib.sha256((B/n).read_bytes()).hexdigest(),h)
 def trace(self,mode):
    mark='TLC_TRAINHABITABLE290_'
    phases=['LOAD','GRAPH','STATIONS','ASSEMBLY','VERIFY_IDLE'] if mode=='build' else ['LOAD','VERIFY_IDLE','CRUISE'] if mode=='cruise' else ['LOAD','VERIFY_IDLE']
    end=(mark+'CRUISE_PASS players=0 native_navigation=1 station_b=1 return_a=1 distance_ge600=1 carriage_preserved=1 schedule_item=1 parked=1 tickets=0'
          if mode=='cruise' else mark+mode.upper()+'_PASS players=0 parked=1 track=384 carriage_blocks=204 seats=4 controls=2 conductors=2 schedule_item=1 tickets=0')
    return ('\n'.join([mark+'NAMESPACE_LOOPBACK_ONLY',*[mark+'STAGE '+x for x in phases],end,'Stopping server','ThreadedAnvilChunkStorage: All dimensions are saved'])+'\n').encode()
 def test_all_three_actual_receipt_contracts(self):
    for mode in ('build','verify','cruise'):
        self.assertTrue(r.parse(self.trace(mode),mode))
    good=self.trace('cruise')
    for bad in (good.replace(b'station_b=1',b'station_b=0'),good.replace(b'distance_ge600=1',b'distance_ge600=0'),good.replace(b'players=0',b'players=1'),good+b'player joined the game\n',good.replace(b'Stopping server\n',b'')):
        with self.assertRaises(r.Refused):r.parse(bad,'cruise')
 def test_separate_native_locks_and_no_motion_shortcut(self):
    p=B/'src/main/java/fr/tlc/trainhabitable'
    host=(p/'TrainHabitableSeed.java').read_text();schedule=(p/'TrainHabitableSchedule.java').read_text()
    self.assertEqual(host.count('private static final boolean ACTIVATION=false;'),1)
    self.assertEqual(schedule.count('private static final boolean CLOSED_PROBE_ACTIVE=false;'),1)
    self.assertIn('train.runtime.setSchedule(schedule(),true)',schedule)
    self.assertIn('train.runtime.getSchedule()==null',schedule)
    for forbidden in ('setPos(', 'teleportTo(', 'startRiding(', 'setDeltaMovement(', '.speed=', '.targetSpeed='):
        self.assertNotIn(forbidden,host+schedule)
    self.assertIn('walk_proven=0 interaction_proven=0 release=0',(B/'run_train_habitable.py').read_text())
 def test_props_closed_and_unique(self):
    p=r.props('a'*32)
    self.assertEqual(p['level-seed'],'2902027');self.assertEqual(p['server-ip'],'127.0.0.1')
    self.assertEqual(p['server-port'],'0')
    self.assertEqual(p['online-mode'],'true');self.assertEqual(p['enforce-whitelist'],'true')
if __name__=='__main__':unittest.main()
