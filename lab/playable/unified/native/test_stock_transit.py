"""Static fixture cross-check for the source-only StockTransitWitness.
Run from repo root: python -B lab/playable/unified/native/test_stock_transit.py
Not a native server run, no writes, no movement, no qualification claim.
"""
import json,re,sys,importlib.util,unittest
from pathlib import Path
BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[3]
JAVA=BASE/'StockTransitWitness.java'
PLAN=json.loads((BASE.parent/'plan.json').read_text())
points={}
for m in re.finditer(r'^        ([A-Z0-9]+)\((\d+),(-?\d+),(-?\d+),(-?\d+),(-?\d+),(-?\d+),(-?\d+),Blocks\.([A-Z_]+)\.defaultBlockState\(\)\)',JAVA.read_text(),re.M):
    name,index,*coords,block=m.groups();coords=list(map(int,coords));points[name.lower()]=(int(index),tuple(coords[:3]),tuple(coords[3:]),'minecraft:'+block.lower())
AIR='minecraft:air'
def source(name):return (BASE/name).read_text()
def base(p):return (p[0],p[1]-1,p[2])
def above(p):return (p[0],p[1]+1,p[2])
def require(test):
    if not test:raise AssertionError()
def require_snippets(s,*snips):
    for x in snips:require(x in s)
def assert_cells(name,fixture):
    for p in points[name][1:3]:
        require(fixture.get(base(p))==points[name][3])
        require(fixture.get(p)==AIR and fixture.get(above(p))==AIR)
def build_box(out,lo,hi,state):
    for x in range(lo[0],hi[0]+1):
      for y in range(lo[1],hi[1]+1):
        for z in range(lo[2],hi[2]+1):out[x,y,z]=state
class Audit(unittest.TestCase):
    def test_exact_roster_hub_reservation_chunk(self):
        names=set(points)
        self.assertEqual(names,{'ground','train','crew120','naval','sub415','civilair','space','discovery','camp'})
        byid={s['id']:s for s in PLAN['stations']}
        host=source('UnifiedCoreHost.java')
        self.assertIn('new BlockPos(-20+10*(n%5),70,-20+10*(n/5))',host)
        labels=re.search(r'HUB_LABELS=List.of\(([^;]+)\);',host).group(1).replace('"','').split(',')
        for name,(index,entry,exit,_) in points.items():
            station=byid[name]
            self.assertEqual(labels[index],station['label'])
            for pos in (entry,exit):
                self.assertTrue(all(lo<=n<=hi for lo,n,hi in zip(station['min'],pos,station['max'])))
        self.assertEqual(len(set(p for _,e,x,_ in points.values() for p in (e,x))),18)
    def test_ticket_halos(self):
        host=source('UnifiedCoreHost.java')
        held=set()
        for x0,x1,z0,z1 in (map(int,m.groups()) for m in re.finditer(r'addChunks\((-?\d+),(-?\d+),(-?\d+),(-?\d+)\)',host)):
            held|={(x,z) for x in range(x0>>4,(x1>>4)+1) for z in range(z0>>4,(z1>>4)+1)}
        self.assertEqual(len(held),178)
        self.assertTrue({(x,z) for x in range(1760>>4,(1823>>4)+1) for z in range(-1056>>4,(-993>>4)+1)}<=held)
        for name,(i,entry,exit,_) in points.items():
            pad=(-20+10*(i%5),71,-20+10*(i//5))
            inspect=held
            for x,y,z in (pad,entry,exit):
                halo={(cx,cz) for cx in range((x-1)>>4,((x+1)>>4)+1) for cz in range((z-1)>>4,((z+1)>>4)+1)}
                self.assertTrue(halo<=inspect,(name,(x,y,z),halo-inspect))
    def test_no_route_authority_and_native_guards(self):
        s=JAVA.read_text()
        for x in ('teleportTo(', 'setBlock(', 'addRegionTicket(', 'addFreshEntity(', 'new FakePlayer(', 'performPrefixedCommand('):
            self.assertNotIn(x,s)
        require_snippets(s,'isFaceSturdy(level,base,Direction.UP)','physical(level,base)','actual.equals(Blocks.AIR.defaultBlockState())','level.areEntitiesLoaded(key)','level.isPositionEntityTicking(center)','level.noCollision(except,body)','clearSable(level,body)','player.isPassenger()','player.isVehicle()','!player.onGround()','standing(station.exit)')
    def test_real_native_negative_contracts(self):
        src=JAVA.read_text();closed=source('StockTransitClosed.java')
        require_snippets(src,'boxes.size()!=3','sableCheck(level,probe)!=SableCheck.OVERLAP','probe.contains(e.position())','getEntities((Entity)null,probe).contains(e)','found.equals(classes)')
        require_snippets(closed,'StockTransitWitness.closedPoint','standing(p).move(.75,0,0)','all.size()!=27','closedSableNegative','closedForeignNegative','emit!=(sample==2)')
        for x in ('teleportTo(', 'setBlock(', 'addRegionTicket(', 'addFreshEntity(', 'new FakePlayer(', 'performPrefixedCommand('):
            self.assertNotIn(x,closed)
    def test_ground(self):
        s=source('GroundStockStation.java')
        require_snippets(s,'X=768,FLOOR=-59','for(int x=-22;x<=22;x++)for(int z=-52;z<=52;z++)need(level.setBlock(new BlockPos(X+x,FLOOR,z),Blocks.STONE.defaultBlockState(),3))','Math.abs(x)==22||Math.abs(z)==52','ANCHOR=new BlockPos(X-1,FLOOR+1,34),CHEST=new BlockPos(X+20,FLOOR+1,34)','sign(new BlockPos(X+20,FLOOR+1,36)','sign(new BlockPos(X+20,FLOOR+1,49)','a[0]>=X-16&&a[3]<=X+16')
        f={};build_box(f,(746,-59,-52),(790,-50,52),AIR);build_box(f,(746,-59,-52),(790,-59,52),'minecraft:stone')
        for x in range(746,791):
          for z in range(-52,53):
            if x in (746,790) or z in (-52,52):f[x,-58,z]='minecraft:oak_fence'
        for p in ((788,-58,34),(788,-58,36),(788,-58,49)):f[p]='fixture_obstacle'
        for p in points['ground'][1:3]:self.assertGreater(p[0],768+16) # outside closed body envelope
        assert_cells('ground',f)
    def test_train_and_crew(self):
        import math
        s=source('TrainStockStation.java')
        require_snippets(s,'private static final int Y=-60','X=crew?1792:768;Z=1024',
            'for(int x=-32;x<=95;x++)for(int z=-8;z<=7;z++)',
            'level.getBlockState(p(x,-1,z)).equals(Blocks.GRASS_BLOCK.defaultBlockState())',
            'for(int y=0;y<=7;y++)need(level.getBlockState(p(x,y,z)).isAir()',
            'int min=base==0?-2:base-8, max=base==0?8:base+2',
            'cell(PLATFORM,p(x,0,5),Blocks.STONE_BRICKS.defaultBlockState())',
            'for(int y=0;y<=1;y++)cell(PLATFORM,p(x,y,4),Blocks.STONE_BRICKS.defaultBlockState())',
            'for(int base:new int[]{-24,0,64,2})cell(PLATFORM,p(base,0,6),barrel)',
            'for(int x=1;x<=5;x++)for(int z=-1;z<=1;z++)',
            'pos.x>=X-3&&pos.x<=X+9&&Math.abs(pos.z-Z)<=2')
        # Native Create expands carriage bounds around Y. Use conservative
        # radius 8 even including station A anchor distance, then lower world
        # bound X-3-.5-(ceil(radius)+1) = X-12.5; old walkways were within.
        parked_min=-3-.5-(math.ceil(math.sqrt(5**2+5**2))+1)
        for station,x in [('train',768),('crew120',1792)]:
            f={};build_box(f,(x-32,-60,1016),(x+95,-53,1031),AIR)
            build_box(f,(x-32,-61,1016),(x+95,-61,1031),'minecraft:grass_block')
            for platform in ((-24,0,64) if station=='crew120' else (0,64)):
                lo=-2 if platform==0 else platform-8;hi=8 if platform==0 else platform+2
                build_box(f,(x+lo,-60,1029),(x+hi,-60,1029),'minecraft:stone_bricks')
            for p in points[station][1:3]:
                self.assertEqual(p[2],1029);self.assertEqual(p[1],-60)
                self.assertLess(p[0]-x+.8,parked_min)
            self.assertEqual({p[0]-x for p in points[station][1:3]},{-16,-18})
            # The entire grass approach to the original A platform (at x-2)
            # is in the preflight footprint, with no track/depot or fixture
            # cell at z+5 until the original one-block step.
            for off in range(-18,-2):
                self.assertEqual(f[x+off,-61,1029],'minecraft:grass_block')
                self.assertEqual(f[x+off,-60,1029],AIR)
                self.assertEqual(f[x+off,-59,1029],AIR)
            self.assertEqual(f[x-2,-60,1029],'minecraft:stone_bricks')
            assert_cells(station,f)
    def test_naval_exact_rle(self):
        raw=json.loads((ROOT/'lab/playable/candidates/naval294/naval-basin-v0.1-fixture-rle.json').read_text())
        s=source('NavalStockStation.java')
        require_snippets(s,'O=new BlockPos(768,-53,-1024)','O.offset(-15,2,-2)','O.offset(-15,2,0)','O.offset(-15,2,2)')
        f={}
        for group in ('guard','solid_stage','water_stage','boat_stage'):
            for y,z,x0,x1,state in raw[group]:
                for x in range(x0,x1+1):f[768+x,-53+y,-1024+z]=state
        for z in (-2,0,2):f[753,-51,-1024+z]='minecraft:oak_sign'
        assert_cells('naval',f)
    def test_sub415_exact_old_geometry_translation(self):
        s=(ROOT/'tests/submarine-player-host/Submarine415StationEntry.java').read_text()
        require_snippets(source('SubmarineStockStation.java'),'DX=1792,DZ=-1024')
        f={};build_box(f,(1760,-49,-1056),(1823,-25,-993),AIR)
        for m in re.finditer(r'new Box\((-?\d+),(-?\d+),(-?\d+),(-?\d+),(-?\d+),(-?\d+),"([^"]+)"\)',s):
            a,b,c,d,e,g,state=m.groups();build_box(f,(1792+int(a),int(b),-1024+int(c)),(1792+int(d),int(e),-1024+int(g)),state)
        for m in re.finditer(r'new (?:Cell|Board)\((-?\d+),(-?\d+),(-?\d+),',s):
            x,y,z=map(int,m.groups());f[1792+x,y,-1024+z]='fixture_obstacle'
        for p in points['sub415'][1:3]:self.assertLess(p[2],-1024-18) # outside water/cabin
        assert_cells('sub415',f)
    def test_air_exact_rectangles(self):
        s=source('AirStockStation.java');require_snippets(s,'X=4096,FLOOR=70','HUB=new BlockPos(X,FLOOR+1,-16)')
        f={}
        for m in re.finditer(r'rectangle\((-?\d+),(-?\d+),(-?\d+),(-?\d+),Blocks\.([A-Z_]+)\.defaultBlockState\(\)\);',s):
            x0,x1,z0,z1,block=m.groups();x0,x1,z0,z1=map(int,(x0,x1,z0,z1))
            build_box(f,(4096+x0,71,z0),(4096+x1,74,z1),AIR);build_box(f,(4096+x0,70,z0),(4096+x1,70,z1),'minecraft:'+block.lower())
        for x in (-7,-3,3,7):f[4096+x,71,-17]='minecraft:oak_sign'
        assert_cells('civilair',f)
    def test_space_exact_stone_floor(self):
        s=source('StockStations.java');require_snippets(s,'for(int x=-775;x<=-761;x++)for(int z=-7;z<=7;z++)for(int y=64;y<=74;y++)','new BlockPos(x,64,z),Blocks.STONE.defaultBlockState()')
        native=source('SpaceStockStation.java');require_snippets(native,'PAD = new BlockPos(-768,65,0)','LaunchPadPartProperty.values().length==9')
        f={};build_box(f,(-775,64,-7),(-761,74,7),AIR);build_box(f,(-775,64,-7),(-761,64,7),'minecraft:stone')
        for p in points['space'][1:3]:
            self.assertGreater(abs(p[0]+768),3);self.assertGreater(abs(p[2]),3)
        assert_cells('space',f)
    def test_discovery_exact_neutral_cells(self):
        s=source('DiscoveryStockStation.java');require_snippets(s,'X=-1792,Y=-60,Z=1024','for(int x=-10;x<=10;x++)for(int z=-7;z<=10;z++)','chunk.getBlockState(foot.below()).equals(Blocks.GRASS_BLOCK.defaultBlockState())')
        f={};build_box(f,(-1802,-60,1017),(-1782,-58,1034),AIR);build_box(f,(-1802,-61,1017),(-1782,-61,1034),'minecraft:grass_block')
        for x,z,b in re.findall(r'p\((-?\d+),(-?\d+)\),Blocks\.([A-Z_]+)',s):f[-1792+int(x),-60,1024+int(z)]='minecraft:'+b.lower()
        assert_cells('discovery',f)
    def test_camp_exact_recipe(self):
        s=source('CampStockStation.java');require_snippets(s,'Y=-60,X=-768,Z=-1024')
        path=ROOT/'tests/camp-home519-520/camp_fixture.py'
        spec=importlib.util.spec_from_file_location('fixture',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);data=m.build()
        f={}
        for key in ('preflight','writes'):
            for (x,y,z),state in data[key]:f[-768+x,-60+y,-1024+z]=state.split('[')[0]
        self.assertTrue(all(list((p[0]+768,p[1]+60,p[2]+1024)) in data['routes'][0] for p in points['camp'][1:3]))
        assert_cells('camp',f)
if __name__=='__main__':unittest.main()
