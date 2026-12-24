"""Pure roster format tests; optional actual archive separately, no runtime."""
import unittest,uuid
import stock7_access_roster as a
class Contract(unittest.TestCase):
    def setUp(self):
        ids=[str(uuid.uuid4()).encode() for _ in range(12)]
        pose=b'0x1.0p0\n0x1.0p0\n0x1.0p0\n'
        self.data={'.attempt':b'ONE CLOSED INSTALL\n','.cart':ids[0]+b'\n','.stocks':b'\n'.join(ids[1:4])+b'\n',
          '.camp-stock':b'\n'.join(ids[4:6])+b'\n','.train-stock':ids[6]+b'\n'+pose,'.crew-train-stock':ids[7]+b'\n'+pose,
          '.ground-stock':ids[8]+b'\n1\n','.naval-stock':ids[9]+b'\n2\n'+pose,
          '.sub415-stock':ids[10]+b'\n3\n','.crew-airship-stock':ids[11]+b' 4 91\n'}
        self.args=(str(uuid.uuid4()),a.i.ARCHIVE_SHA,a.i.PROOF_SHA,a.i.PROVENANCE_SHA,a.i.SOURCE_COMMIT)
    def test_exact_roster(self):
        raw=a.make(self.data,*self.args)
        self.assertEqual(len(raw.splitlines()),11)
        self.assertEqual(raw.splitlines()[0].decode(),'TLC_STOCK_ACCESS_7 '+' '.join(self.args))
        self.assertEqual(tuple(x.split(b' ')[0].decode() for x in raw.splitlines()[1:]),a.NAMES)
        self.assertEqual(raw,a.make(dict(reversed(list(self.data.items()))),*self.args))
    def test_fail_closed_binding(self):
        for index in range(1,5):
            wrong=list(self.args);wrong[index]='0'*len(wrong[index])
            with self.assertRaises(ValueError):a.make(self.data,*wrong)
        with self.assertRaises(ValueError):a.make(self.data,str(uuid.uuid1()),*self.args[1:])
    def test_missing_extra_duplicate_identity_duplicate_slot_preset(self):
        for n,value in (('.crew-airship-stock',self.data['.crew-airship-stock'].replace(b' 91\n',b' 90\n')),
          ('.crew-airship-stock',self.data['.crew-airship-stock'].replace(b' 4 91\n',b' 1 91\n')),
          ('.crew-airship-stock',self.data['.crew-airship-stock'].replace(b' 4 91\n',b' 16384 91\n')),
          ('.cart',self.data['.ground-stock'].splitlines()[0]+b'\n'),('.cart',b'00000000-0000-0000-0000-000000000000\n')):
            other=dict(self.data);other[n]=value
            with self.assertRaises(ValueError):a.make(other,*self.args)
        for other in (dict(self.data,unknown=b'bad'),{k:v for k,v in self.data.items() if k!='.crew-airship-stock'}):
            with self.assertRaises(ValueError):a.make(other,*self.args)
    def test_java_source_separate_and_read_only(self):
        from pathlib import Path
        raw=Path(__file__).with_name('StockReadback.java').read_text()
        for value in ('TLC_STOCK_ACCESS_7','identities.size()==12','crewAirship.slot','nativeContainer.getLogSideLength()','side!=7','nativeContainer.getSubLevel(r.slot&127,r.slot>>7)','nativeSlot!=b','nativeContainer!=container.value()','crewAirshipReady()','getLinearVelocity','getAngularVelocity','getGasOutput','getScaledThrust','EntityCreationType.CHECK'):
            self.assertIn(value,raw)
        for value in ('setBlock(','setValue(','setDeltaMovement(','teleportTo(','allocateSubLevel(','new FakePlayer','addListener('):
            self.assertNotIn(value,raw)
        self.assertIn('TLC_STOCK_ACCESS_1',Path(__file__).parents[1].joinpath('stock64/StockReadback.java').read_text())
if __name__=='__main__':unittest.main()
