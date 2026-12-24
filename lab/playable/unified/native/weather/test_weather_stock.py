"""Static source/pack/bytecode audit only. No Minecraft runtime.
Usage from this directory: python -B test_weather_stock.py [-v]
Optional exact patched-bytecode probe: python -B test_weather_stock.py --patched-jar /path/to/neoforge-21.1.268-server.jar -v
"""
import argparse,hashlib,json,re,subprocess,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[4]
JAR=None
if __name__=='__main__':
    cli=argparse.ArgumentParser(add_help=False)
    cli.add_argument('--patched-jar',type=Path,help='optional exact patched NeoForge server JAR bytecode probe')
    opts,remaining=cli.parse_known_args()
    if opts.patched_jar is not None:
        JAR=opts.patched_jar.resolve()
        if not JAR.is_file():cli.error('--patched-jar must identify a regular file')
    # Preserve ordinary unittest options (--verbose, test names, etc.).
    sys.argv=[sys.argv[0],*remaining]
ORIGINAL=ROOT/'tests/weather-lab/src/main/java/fr/tlc/weather/lab/WeatherLab.java'
SOURCE=HERE/'UnifiedWeatherStock.java'
sys.path.insert(0,str(HERE))
sys.path.insert(0,str(ROOT/'lab/playable/unified/native'))
import closed_pack
from weather_pack import KEY,PIN,add_weather

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def normalized(s):
    return re.sub(r'\s+','',re.sub(r'//[^\n]*','',s)).replace('Action','Panel')
def body(s,begin,end):
    return s[s.index(begin):s.index(end)]
def javap(cls):
    # Disassembler only, not a loaded/running game nor a class initializer.
    return subprocess.check_output(['java','-m','jdk.jdeps/com.sun.tools.javap.Main','-cp',str(JAR),'-c','-p',cls],text=True,timeout=10)
def method(s,name):
    m=re.search(r'^  (?:public|private|protected) [^\n]*\b'+name+r'\([^\n]*\);\n    Code:\n(.*?)(?=\n  (?:public|private|protected)|\n\})',s,re.M|re.S)
    if not m:raise AssertionError(name)
    return m.group(1).strip()

class WeatherAudit(unittest.TestCase):
    def test_exact_native_fixture(self):
        self.assertEqual(sha(ORIGINAL),'b47dc3af28f29f587a38613fc1dd75a567dd439d0aef05ed9cd0818b8fef769d')
        o=ORIGINAL.read_text();n=SOURCE.read_text()
        self.assertEqual(normalized(body(o,'private static final Map<BlockPos,Action> PANEL','static BlockPos spawn()')),normalized(body(n,'private static final Map<BlockPos,Panel> PANEL','static final BlockPos INSIDE')))
        self.assertEqual(normalized(body(o,'private static Map<BlockPos,BlockState> geometry()','static void preflight')),normalized(body(n,'private static Map<BlockPos,BlockState> geometry()','private void scope()')))
        self.assertIn('EXPECTED.size()==175&&PANEL.size()==7',n)
        self.assertIn('checked==1156',n)
        self.assertIn('level.getEntities((Entity)null,ZONE).isEmpty()',n)
    def test_reservation_and_scope(self):
        plan=json.loads((ROOT/'lab/playable/unified/plan.json').read_text())
        weather=next(s for s in plan['stations'] if s['id']=='weather')
        self.assertEqual(weather['dimension'],'tlc_unified:weather_test')
        self.assertEqual(weather['min'],[-256,-64,-256]);self.assertEqual(weather['max'],[255,319,255])
        for x,y,z in [(-6,-61,-5),(10,-57,11),(2,-60,0),(2,-60,7)]:
            self.assertTrue(all(lo<=v<=hi for lo,v,hi in zip(weather['min'],(x,y,z),weather['max'])))
        n=SOURCE.read_text()
        for snip in ('level!=level.getServer().overworld()','level.getSeed()==5462026L','instanceof DerivedLevelData','level.getServer().getPlayerList().getPlayers().isEmpty()','level.getForcedChunks().isEmpty()','isPositionTicking(key)','areEntitiesLoaded(key)','isPositionEntityTicking'):
            self.assertIn(snip,n)
    def test_single_pack_addition_and_exact_generator(self):
        before=closed_pack.build(ROOT);self.assertEqual(len(before),5)
        after=add_weather(before);self.assertEqual(set(after)-set(before),{KEY})
        self.assertTrue(all(after[k]==v for k,v in before.items()))
        self.assertEqual(add_weather(before),after)
        self.assertEqual(sha(HERE/KEY),PIN)
        doc=json.loads(after[KEY]);settings=doc['generator']['settings']
        self.assertEqual(doc['type'],'minecraft:overworld')
        self.assertEqual(doc['generator']['type'],'minecraft:flat')
        self.assertEqual(settings['biome'],'minecraft:plains')
        self.assertFalse(settings['lakes']);self.assertFalse(settings['features']);self.assertEqual(settings['structure_overrides'],[])
        self.assertEqual(settings['layers'],[{'block':'minecraft:bedrock','height':1},{'block':'minecraft:dirt','height':2},{'block':'minecraft:grass_block','height':1}])
        self.assertEqual(sum(layer['height'] for layer in settings['layers'])-64-1,-61)
        self.assertFalse(any('tags/function' in k for k in set(after)-set(before)))
        with self.assertRaises(ValueError):add_weather(after)
        with tempfile.TemporaryDirectory() as d:
            base=Path(d);p=base/KEY;p.parent.mkdir(parents=True);p.write_bytes(after[KEY]+b' ')
            with self.assertRaises(ValueError):add_weather(before,base)
    @unittest.skipUnless(JAR is not None,"optional exact patched JAR not provided; bytecode probe was not executed")
    def test_no_independent_vanilla_weather_bytecode(self):
        self.assertEqual(sha(JAR),'1e2d1236b58e4a975382a365fc6b91e2f2583a18fb3c4119700e17724b5f6331')
        derived=javap('net.minecraft.world.level.storage.DerivedLevelData')
        server=javap('net.minecraft.server.MinecraftServer')
        native=javap('net.minecraft.server.level.ServerLevel')
        for getter in ('getDayTime','isRaining','isThundering','getRainTime','getThunderTime','getClearWeatherTime'):
            self.assertIn('ServerLevelData.'+getter,method(derived,getter))
        for setter in ('setDayTime','setRaining','setThundering','setRainTime','setThunderTime','setClearWeatherTime'):
            self.assertEqual(method(derived,setter),'0: return')
        # NeoForge fractional day-time setters can mutate the wrapped primary.
        for setter in ('setDayTimeFraction','setDayTimePerTick'):
            self.assertIn('ServerLevelData.'+setter,method(derived,setter))
        self.assertIn('DerivedLevelData."<init>"',server)
        self.assertIn('ServerLevelData.setDayTime',method(native,'setDayTime'))
        self.assertIn('ServerLevelData.setRaining',method(native,'setWeatherParameters'))
    def test_no_global_or_route_mutation_and_observation(self):
        n=SOURCE.read_text()
        for x in ('setWeatherParameters(', 'setDayTime(', 'setDayTimeFraction(', 'setDayTimePerTick(', 'setRaining(', 'setThundering(', 'setRainLevel(', 'setThunderLevel(', 'setDefaultSpawnPos(', 'getRule(', 'teleportTo(', 'addRegionTicket(', 'addFreshEntity(', 'new FakePlayer(', 'performPrefixedCommand(', 'halt(', '@SubscribeEvent', '@Mod('):
            self.assertNotIn(x,n)
        for x in ('before.equals(primary())','data.getRainTime()','data.getDayTimeFraction()','now==priorTick+1','++samples==21','level.canSeeSky(INSIDE)','level.canSeeSky(OUTSIDE)','level.isRainingAt(INSIDE)','level.isRainingAt(OUTSIDE)','physical(p).equals(wanted)','getBrightness(LightLayer.BLOCK','getBrightness(LightLayer.SKY'):
            self.assertIn(x,n)
        cold=body(n,'void cold(){','record Ambient')
        self.assertNotIn('setBlock(',cold)
if __name__=='__main__':unittest.main()
