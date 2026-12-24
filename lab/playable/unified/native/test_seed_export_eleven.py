"""Offline-only exact 11 export contract. Synthetic NBT/pages, no native run."""
import gzip, json, re, shutil, struct, tarfile, tempfile, unittest, uuid
from pathlib import Path
import seed_export as e
import sable_roster as roster
import test_seed_export as ten

def named(t,n):b=n.encode('ascii');return bytes([t])+struct.pack('>H',len(b))+b
def nbt(fields):return gzip.compress(named(10,'')+b''.join(fields)+b'\0',mtime=0)
def ints(n,values):return named(11,n)+struct.pack('>i',len(values))+b''.join(struct.pack('>i',x) for x in values)
def longwords(n,values):return named(12,n)+struct.pack('>i',len(values))+b''.join(struct.pack('>q',x) for x in values)
def integer(n,val):return named(3,n)+struct.pack('>i',val)
def compound(n,fields):return named(10,n)+b''.join(fields)+b'\0'
def holding(store,record):return nbt([ints('pointers',[(store<<16)|record])])
def body(ident,slot):
    x=slot%128;z=slot//128
    return nbt([ints('uuid',struct.unpack('>4i',uuid.UUID(ident).bytes)),compound('plot',[integer('plot_x',x),integer('plot_z',z)])])
def occupancy(slots):
    words=[0]*(max(slots)//64+1)
    for slot in slots:words[slot//64]|=1<<(slot%64)
    signed=[x-(1<<64) if x>=1<<63 else x for x in words]
    return nbt([compound('data',[longwords('sub_level_occupancy',signed)]),integer('DataVersion',3955)])
def page(sector,records):
    raw=bytearray(4096+sector*len(records))
    for j,(index,compressed) in enumerate(records.items()):
        assert len(compressed)+5<=sector
        start=4096//sector+j
        struct.pack_into('>I',raw,index*4,(start<<8)|1)
        struct.pack_into('>I',raw,start*sector,len(compressed)+1)
        raw[start*sector+5:start*sector+5+len(compressed)]=compressed
    return bytes(raw)

class TestEleven(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.base=Path(self.temp.name).resolve()
        self.source=self.base/'seed';self.world=self.source/e.WORLD;self.world.mkdir(parents=True)
        self.mark=dict(ten.MARK)
        self.mark['.cart']=b'11111111-1111-4111-8111-111111111111\n'
        self.ids=['22222222-2222-4222-8222-222222222222','33333333-3333-4333-8333-333333333333','44444444-4444-4444-8444-444444444444']
        self.slots=[0,129,16383] # explicitly unrelated to page/record indices.
        for n,i,slot in zip(roster.BODY_MARKERS,self.ids,self.slots):
            self.mark[n]=(i+'\n'+str(slot)+'\n').encode()+ (ten.POSE if n=='.naval-stock' else b'')
        self.regions=[(1,0),(1,-2),(3,-3)]
        self.indices=[(7,5),(17,22),(0,101)]
        self.put('level.dat',ten.NBT);self.put('session.lock',bytes.fromhex('e29883'))
        self.put(roster.OCCUPANCY,occupancy(self.slots))
        for n,value in e.COMMAND_NBT.items():self.put(n,ten.command_nbt(value))
        self.put('entities/r.0.0.mca',b'')
        self.put('region/r.-10.20.mca',bytes(8192))
        for region,pair,ident,slot in zip(self.regions,self.indices,self.ids,self.slots):
            r='sublevels/r.%d.%d'%region;store,record=pair
            self.put(r+'.slvlr',page(128,{11:holding(store,record)}))
            self.put(r+'.'+str(store)+'.slvls',page(4096,{record:body(ident,slot)}))
            (self.world/(r+'.r')).mkdir();(self.world/(r+'.'+str(store)+'.s')).mkdir()
        for dim in e.DIMS:(self.world/'dimensions'/'ad_astra'/dim).mkdir(parents=True)
        for dim in ('DIM1','DIM-1'):(self.world/dim/'sublevels').mkdir(parents=True)
        for n,b in e.pack_build().items():self.put(e.PACK+n,b)
        (self.world/'playerdata').mkdir()
        for n,b in self.mark.items():(self.source/n).write_bytes(b)
        self.cold=self.base/'cold';shutil.copytree(self.source,self.cold)
    def tearDown(self):self.temp.cleanup()
    def put(self,n,b):
        p=self.world/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
    def index(self):return {p.relative_to(self.world).as_posix():e.sha(p.read_bytes()) for p in self.world.rglob('*') if p.is_file()}
    def export(self,name='out',markers=None):
        return e.export_eleven(source=self.source,cold=self.cold,original=self.index(),expected_markers=self.mark if markers is None else markers,
           destination=self.base/name,source_commit='a'*40,source_run='123')
    def rewrite_marker(self,name,raw):
        self.mark[name]=raw
        for p in (self.source,self.cold):(p/name).write_bytes(raw)
    def test_exact_three_body_archive(self):
        before=self.index()
        proof=self.export();self.assertEqual(proof,self.export('out2'));self.assertEqual(before,self.index())
        self.assertEqual((proof['schema'],proof['stations'],proof['marker_files'],proof['sable_bodies']),(2,11,9,3))
        self.assertFalse(proof['canonical_cold']);self.assertEqual(proof['normalization_pages'],0)
        self.assertEqual((self.base/'out'/'seed.tar.gz').read_bytes(),(self.base/'out2'/'seed.tar.gz').read_bytes())
        with tarfile.open(self.base/'out'/'seed.tar.gz','r:gz') as t:
            manifest=json.load(t.extractfile('manifest.json'))
            self.assertEqual(manifest['stations'],11);self.assertEqual(manifest['sable_bodies'],3)
            self.assertNotIn('world/session.lock',t.getnames());self.assertNotIn('playerdata',manifest['directories'])
            self.assertEqual(len(manifest['directories']),proof['directory_count'])
            self.assertEqual(t.extractfile('markers/.sub415-stock').read(),self.mark['.sub415-stock'])
    def test_v1_does_not_accept_eleven(self):
        with self.assertRaises(e.Refused):e.export(source=self.source,cold=self.cold,original=self.index(),expected_markers=self.mark,
           destination=self.base/'old',source_commit='a'*40,source_run='123')
    def test_missing_and_duplicate_marker(self):
        bad=dict(self.mark);bad.pop('.sub415-stock')
        with self.assertRaisesRegex(e.Refused,'marker_set'):self.export(markers=bad)
        self.rewrite_marker('.sub415-stock',(self.ids[1]+'\n'+str(self.slots[2])+'\n').encode())
        with self.assertRaisesRegex(e.Refused,'marker_identity'):self.export()
    def test_duplicate_slot(self):
        self.rewrite_marker('.sub415-stock',(self.ids[2]+'\n'+str(self.slots[0])+'\n').encode())
        with self.assertRaisesRegex(e.Refused,'marker_identity'):self.export()
    def test_mismatched_cold_marker(self):
        (self.cold/'.sub415-stock').write_bytes(b'wrong')
        with self.assertRaisesRegex(e.Refused,'marker_bytes'):self.export()
    def test_missing_occupancy_bit(self):
        self.put(roster.OCCUPANCY,occupancy(self.slots[:2]))
        with self.assertRaisesRegex(e.Refused,'sable_occupancy_roster'):self.export()
    def test_wrong_occupancy_bit(self):
        self.put(roster.OCCUPANCY,occupancy([*self.slots[:2],55]))
        with self.assertRaisesRegex(e.Refused,'sable_occupancy_roster'):self.export()
    def test_body_uuid(self):
        self.put('sublevels/r.3.-3.0.slvls',page(4096,{101:body('55555555-5555-4555-8555-555555555555',self.slots[2])}))
        with self.assertRaisesRegex(e.Refused,'sable_body_slot'):self.export()
    def test_body_plot_slot(self):
        self.put('sublevels/r.3.-3.0.slvls',page(4096,{101:body(self.ids[2],5)}))
        with self.assertRaisesRegex(e.Refused,'sable_body_slot'):self.export()
    def test_holding_pointer_unresolved(self):
        self.put('sublevels/r.3.-3.slvlr',page(128,{11:holding(0,102)}))
        with self.assertRaisesRegex(e.Refused,'sable_pointer_roster'):self.export()
    def test_orphan_storage_record(self):
        self.put('sublevels/r.3.-3.0.slvls',page(4096,{101:body(self.ids[2],self.slots[2]),102:body(self.ids[2],self.slots[2])}))
        with self.assertRaisesRegex(e.Refused,'sable_record_roster'):self.export()
    def test_region_wrong_body(self):
        self.put('sublevels/r.3.-3.0.slvls',page(4096,{101:body(self.ids[0],self.slots[0])}))
        with self.assertRaisesRegex(e.Refused,'sable_body_region'):self.export()
    def test_stale_hold_and_unknown_directory(self):
        p=self.world/'sublevels/r.3.-3.0.slvls'
        raw=bytearray(p.read_bytes());raw[-1]=1;p.write_bytes(raw)
        with self.assertRaisesRegex(e.Refused,'sable_stale_hold'):self.export()
        self.put('sublevels/r.3.-3.0.slvls',page(4096,{101:body(self.ids[2],self.slots[2])}))
        n='sublevels/r.3.-4.r';(self.world/n).mkdir()
        with self.assertRaisesRegex(e.Refused,'unknown_directory') as cm:self.export()
        self.assertEqual(cm.exception.path_sha256,e.sha(n.encode('ascii')));self.assertNotIn(n,str(cm.exception))
    def test_exact_eleven_projection(self):
        # Historical scope remains independent of the changed product map.
        for halo in range(9):
            self.assertEqual(ten.projected_regions(ten.HISTORICAL_ELEVEN_RECTANGLES,halo),e.ELEVEN_REGIONS)
        self.assertEqual(len(e.ELEVEN_REGIONS),24)
        self.assertEqual(e.ELEVEN_REGIONS-e.SABLE_REGIONS,{(3,-3),(3,-2)})
        source,current=ten.current_rectangles()
        self.assertEqual(current,ten.JOINT_HABITABLE_RECTANGLES)
        self.assertIn('TICKET_RADIUS=2;',source)
        for halo in range(9):
            actual=ten.projected_regions(current,halo)
            self.assertEqual(actual,e.ELEVEN_REGIONS|ten.joint_extra_regions(halo))
        self.assertEqual(len(ten.projected_regions(current,8)),28)
        # All newly projected pairs are STILL refused by the old exporter.
        # Actual joint seed/cold must establish the real directory/page roster.
        for x,z in sorted(ten.joint_extra_regions(8)):
            name=f'sublevels/r.{x}.{z}.r';path=self.world/name
            path.mkdir()
            try:
                with self.assertRaisesRegex(e.Refused,'unknown_directory') as cm:self.export()
                self.assertEqual(cm.exception.category,'overworld_sable_directory')
                self.assertEqual(cm.exception.path_sha256,e.sha(name.encode('ascii')))
            finally:path.rmdir()
    def test_joint_export_authority_held(self):
        import os,run_closed
        from unittest.mock import patch
        # Even with export flag, historical branch and actor shape explicitly
        # presented, the new runner refuses before filesystem/native work.
        with patch.dict(os.environ,{'TLC_UNIFIED_ELEVEN_EXPORT':'yes','TLC_UNIFIED_CORE_ARMED':'yes',
            'GITHUB_REF':run_closed.ELEVEN_EXPORT_BRANCH,'GITHUB_ACTOR':'Braoux'},clear=True):
            with self.assertRaises(RuntimeError):run_closed.gate(None,'union')
            self.assertIsNone(run_closed._EXPORT_AUTHORITY)
            self.assertFalse(run_closed.export_authorized(object(),None))
if __name__=='__main__':unittest.main()
