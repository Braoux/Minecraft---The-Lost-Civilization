import sys,unittest,tempfile,hashlib
from pathlib import Path
from closed_pack import ROOT,build,install
from parse_closed import MARKS,TRAVEL,PARK_WITNESS,parse,diagnostics,UNION_MARK
HERE=Path(__file__).resolve().parent
class ClosedTest(unittest.TestCase):
    def raw(self,mode):
        return ('TLC_UNIFIED_CORE_NAMESPACE_LOOPBACK_ONLY\n'+UNION_MARK+'\n'+'\n'.join('TLC_UNIFIED_CORE_RAIL_TRAVEL signed=18.52100 stable=21 create_active=1' if x==TRAVEL else 'TLC_UNIFIED_CORE_RAIL_PARK_WITNESS samples=45 gaps=0' if x==PARK_WITNESS else x for x in MARKS[mode])+'\n').encode()
    def test_seed_cold(self):
        for mode in MARKS:self.assertEqual(len(parse(self.raw(mode),0,mode,'union')),len(MARKS[mode])+1)
    def test_missing_reordered_duplicate(self):
        raw=self.raw('seed');lines=raw.splitlines()
        for bad in (lines[:-1],lines+[lines[-1]],lines[:2]+[lines[3],lines[2]]+lines[4:]):self.assertIsNone(parse(b'\n'.join(bad),0,'seed','union'))
    def test_nonzero_and_actor_and_low_travel(self):
        raw=self.raw('seed')
        for bad,code in [(raw,1),(raw+b'joined the game',0),(raw.replace(b'18.52100',b'14.99999'),0),(raw.replace(b'18.52100',b'30.00000'),0)]:self.assertIsNone(parse(bad,code,'seed','union'))
    def test_diagnostics(self):
        raw=b'TLC_UNIFIED_CORE_REFUSED stage=hub phase=0\nTLC_UNIFIED_CORE_REFUSED stage=unknown phase=0\nSECRET /path\n'
        self.assertEqual(diagnostics(raw),['TLC_UNIFIED_CORE_REFUSED stage=hub phase=0'])
    def test_pack_exact_and_inert(self):
        files=build();self.assertEqual(len(files),5)
        self.assertEqual(set(files),{'pack.mcmeta','data/tlc_unified/function/install_hub.mcfunction','data/tlc_playlab/function/build_station.mcfunction','data/tlc_playlab/function/smoke.mcfunction','data/tlc_rail_lab/function/install.mcfunction'})
        self.assertFalse(any('tags/function' in k or 'return_' in k or 'enter_' in k or 'reset' in k for k in files))
        self.assertEqual(build(),files)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'pack';install(p);self.assertEqual({x.relative_to(p).as_posix():x.read_bytes() for x in p.rglob('*') if x.is_file()},files)
            with self.assertRaises(ValueError):install(p)
    def test_source_pins(self):
        import run_closed
        raw=(HERE/'UnifiedCoreHost.java').read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),run_closed.JAVA_PIN)
        active=run_closed.activate(raw);self.assertEqual(raw.count(b'ACTIVATION=false'),1);self.assertIn(b'ACTIVATION=true',active)
        with self.assertRaises(RuntimeError):run_closed.activate(raw+b'\n')
    def test_no_access_or_respawn(self):
        source=(HERE/'UnifiedCoreHost.java').read_text()
        self.assertNotIn('teleport',source);self.assertNotIn('FakePlayer',source)
        self.assertEqual(source.count('function tlc_rail_lab:install'),1)
        self.assertIn('cold',source);self.assertIn('elapsed!=40&&elapsed!=80',source)
        self.assertIn('createActive(true)',source);self.assertIn('resetLane(c)',source);self.assertIn('foreign.getBoundingBox().intersects(LANE)',source)
    def test_exact_server_union_and_explicit_client_hold(self):
        import union_profile
        entries,hold=union_profile.profile()
        self.assertEqual(len(entries),9);self.assertEqual(len(union_profile.MODS),10)
        self.assertNotIn(hold['path'].split('/')[1],entries)
        self.assertEqual(hold['env']['server'],'unsupported')
        self.assertIn('create_submarine-3.4.8.jar',entries)
        self.assertIn('adastra-1.21.1-1.16.26-neoforge.jar',entries)
        self.assertIn('immersive_aircraft-neoforge-1.7.0+1.21.1.jar',entries)
    def test_union_parser_requires_loaded_mod_witness(self):
        from parse_closed import UNION_MARK
        raw=self.raw('seed')
        self.assertIsNone(parse(raw.replace(UNION_MARK.encode()+b"\n",b""),0,'seed','union'))
        self.assertIsNotNone(parse(raw,0,'seed','union'))
        self.assertIsNone(parse(raw,0,'seed','core'))
    def test_nested_sodium_metadata(self):
        import union_profile,io,zipfile
        def jar(meta,nested=None):
            buf=io.BytesIO()
            with zipfile.ZipFile(buf,'w') as z:
                z.writestr('META-INF/neoforge.mods.toml',meta)
                if nested:z.writestr('META-INF/jarjar/nested.jar',nested)
            return buf.getvalue()
        nested=jar('[[mods]]\nmodId="veil"\n[[dependencies.veil]]\nmodId="sodium"\ntype="required"\nside="CLIENT"\nversionRange="[0.6,)"\n')
        report=union_profile.inspect('example.jar',jar('[[mods]]\nmodId="deep_seas"\n',nested))
        self.assertEqual(report['nested_jars'],1);self.assertEqual(report['client_requires_sodium'],['veil'])
        self.assertEqual(report['mod_ids'],['deep_seas','veil'])
    def test_native_transit_plan_binding(self):
        import json
        plan=json.loads((ROOT/'lab/playable/unified/plan.json').read_text())
        by={x['id']:x for x in plan['stations']}
        java=(HERE/'TransitSafety.java').read_text()
        for name,coords in [('HUB',plan['hub']['arrival']),('CREATE_ENTRY',by['create']['arrival']),('CREATE_RETURN',by['create']['return']),('RAIL_ENTRY',by['rail']['arrival']),('RAIL_RETURN',by['rail']['return'])]:
            self.assertIn(name+'(new BlockPos('+','.join(map(str,coords))+')',java)
        self.assertIn('level.noCollision(except,body)',java);self.assertIn('getBoundingBox().move',java)
        self.assertIn('s.enforceSecureProfile()',java);self.assertIn('p instanceof FakePlayer',java)
        self.assertNotIn('addRegionTicket',java)
        self.assertIn('Point.RAIL_RETURN)&&to==Point.HUB',java)
    def test_native_stock_guards(self):
        import run_closed
        for n,pin in run_closed.STOCK_PINS.items():
            src=(HERE/n).read_bytes();self.assertEqual(hashlib.sha256(src).hexdigest(),pin)
            for forbidden in (b'getGameRules()',b'setDefaultSpawnPos',b'addRegionTicket',b'addPassenger'):
                self.assertNotIn(forbidden,src)
            if n=='StockTransitWitness.java':
                self.assertIn(b'player instanceof FakePlayer',src)
                self.assertNotIn(b'new FakePlayer',src)
            else:self.assertNotIn(b'FakePlayer',src)
        source=(HERE/'UnifiedCoreHost.java').read_text()
        self.assertEqual(source.count('stocks.seed()'),1)
        self.assertIn('if(mode.equals("seed")){install();return;}',source)
        self.assertIn('if(mode.equals("cold")){stocks.cold();ancillary.cold();trainStock.cold();crewStock.cold();ground.cold();naval.cold();submarine.cold();}',source)
        self.assertIn('park==24||park==45',source)
        for marker in ('STOCK_INSTALLED','STOCK_SEED_VALIDATED'):
            raw=self.raw('seed');self.assertIsNone(parse(b'\n'.join(x for x in raw.splitlines() if marker.encode() not in x),0,'seed','union'))
    def test_exact_common_storage_compile_members(self):
        import run_closed,zipfile
        name='common-storage-lib-neoforge-1.21.1-0.0.10.jar'
        with tempfile.TemporaryDirectory() as d:
            base=Path(d);mods=base/'mods';mods.mkdir()
            members=[f'META-INF/jars/common-storage-lib-{n}-neoforge-1.21.1-0.0.10.jar' for n in ('data','lookup','resources')]
            with zipfile.ZipFile(mods/name,'w') as z:
                for n in members:z.writestr(n,b'fixture')
            paths=run_closed.stock_compile_refs(base,mods)
            self.assertEqual(len(paths),3);self.assertTrue(all(p.read_bytes()==b'fixture' for p in paths))
            # Extra nested members must fail closed instead of being compiled.
            extra=base/'extra';extra.mkdir();mods2=extra/'mods';mods2.mkdir()
            with zipfile.ZipFile(mods2/name,'w') as z:
                for n in members+['surprise.jar']:z.writestr(n,b'fixture')
            with self.assertRaises(RuntimeError):run_closed.stock_compile_refs(extra,mods2)
    def test_exact_common_ancillary_recipe(self):
        import run_closed
        raw=run_closed.camp_recipe()
        self.assertEqual(len(raw),108293)
        camp=(HERE/'CampStockStation.java').read_text();discovery=(HERE/'DiscoveryStockStation.java').read_text()
        self.assertIn('X=-768,Z=-1024',camp);self.assertIn('X=-1792,Y=-60,Z=1024',discovery)
        for src in (camp,discovery):
            for forbidden in ('setDefaultSpawnPos','getGameRules()','addRegionTicket','.teleport','setTame('):
                self.assertNotIn(forbidden,src)
        source=(HERE/'UnifiedCoreHost.java').read_text();self.assertEqual(source.count('ancillary.seed()'),1)
        self.assertIn('if(mode.equals("cold")){stocks.cold();ancillary.cold();trainStock.cold();crewStock.cold();ground.cold();naval.cold();submarine.cold();}',source)
        for marker in ('ANCILLARY_INSTALLED','ANCILLARY_SEED_VALIDATED'):
            raw=self.raw('seed');self.assertIsNone(parse(b'\n'.join(x for x in raw.splitlines() if marker.encode() not in x),0,'seed','union'))
    def test_bounded_stock_diagnostics(self):
        raw=b'TLC_UNIFIED_CORE_STOCK_REFUSAL gate=space_seed detail=pad_pose\nTLC_UNIFIED_CORE_ANCILLARY_REFUSAL camp_phase=VERIFY_ANIMALS\nTLC_UNIFIED_CORE_STOCK_REFUSAL gate=space_seed detail=/private/path\n'
        self.assertEqual(len(diagnostics(raw)),2)
        self.assertIsNone(parse(self.raw('seed')+raw,0,'seed','union'))
    def test_entity_readiness_before_any_seed(self):
        src=(HERE/'UnifiedCoreHost.java').read_text()
        gate=src.index('!level.areEntitiesLoaded(c.toLong())')
        self.assertLess(gate,src.index('if(mode.equals("seed")){install();return;}',gate))
        self.assertIn('!level.isPositionEntityTicking',src)
        self.assertIn('if(phase==0&&++settle<3)return;',src)
        for mode in ('seed','cold'):
            raw=self.raw(mode);self.assertIsNone(parse(b'\n'.join(x for x in raw.splitlines() if b'ENTITY_CHUNKS_READY' not in x),0,mode,'union'))
    def test_native_train_relocated_and_guarded(self):
        src=(HERE/'TrainStockStation.java').read_text()
        for required in ('X=crew?1792:640;Z=1024','TRACK.size()==384&&CARRIAGE.size()==204','st.assemble(null)',
            'cc.hasForwardControls()&&cc.hasBackwardControls()&&cc.getSeats().size()==4',
            't.graph==station(SA).edgePoint.determineGraphLocation().graph','t.getCurrentStation()==station(SA).getStation()',
            'Math.abs(t.speed)<.0001','pos.distanceTo(parked)<.05','level.areEntitiesLoaded(cp.toLong())'):
            self.assertIn(required,src)
        for forbidden in ('setDefaultSpawnPos','setChunkForced','addRegionTicket','getGameRules()','@Mod','@SubscribeEvent','halt(false)','saveEverything','FakePlayer','teleportTo'):
            self.assertNotIn(forbidden,src)
        self.assertEqual(src.count('st.assemble(null)'),1)
        self.assertIn('if(++idle>=21)',src)
        host=(HERE/'UnifiedCoreHost.java').read_text()
        self.assertEqual(host.count('trainStock.begin()'),1)
        self.assertIn('if(!trainStock.ready()||!crewStock.ready()||!ground.ready()||!naval.ready()||!submarine.ready())return;',host)
        raw=self.raw('seed')
        self.assertIsNone(parse(b'\n'.join(x for x in raw.splitlines() if b'TRAIN_SEED_VALIDATED' not in x),0,'seed','union'))
    def test_crew_distinct_native_contract(self):
        src=(HERE/'TrainStockStation.java').read_text()
        host=(HERE/'UnifiedCoreHost.java').read_text()
        for required in ('!ZONE.intersects(other.ZONE)','trains.keySet().equals(expected)','other.graph!=t.graph',
            'peer.ready()&&peer.trainId!=null','crew?".crew-train-stock":".train-stock"',
            'cc.getStorage()==t.carriages.get(0).storage','all.size()==2','t.fuelTicks==0',
            'count(barrel(p(0,0,6)),Items.COAL)==2','empty==1&&loaded==1','gc.graph==ga.graph'):
            self.assertIn(required,src)
        self.assertIn('addChunks(1760,1887,1016,1031)',host)
        self.assertIn('trainStock.pairWith(crewStock)',host)
        self.assertEqual(host.count('crewStock.begin()'),1)
        for mode,marker in [('seed',b'CREW_SEED_VALIDATED'),('cold',b'CREW_COLD_SECOND')]:
            raw=self.raw(mode)
            self.assertIsNone(parse(b'\n'.join(x for x in raw.splitlines() if marker not in x),0,mode,'union'))
            self.assertIsNone(parse(raw.replace(b'distinct_graphs=2',b'distinct_graphs=1'),0,mode,'union'))
    def test_ground_common_ledger(self):
        src=(HERE/'GroundStockStation.java').read_text();ledger=(HERE/'SableLedger.java').read_text()
        host=(HERE/'UnifiedCoreHost.java').read_text()
        for fragment in ('ledger.initialize()','ledger.verify();body=','slot=ledger.register(body)','ledger.bind(id,slot)','ledger.body(id)','checkComponents(mapped)','new ItemStack(Items.COAL,8)'):
            self.assertIn(fragment,src)
        for fragment in ('after.bodies.keySet().equals(ids)','missing.isEmpty()','added.cardinality()==1','s.slots.equals(slots())'):
            self.assertIn(fragment,ledger)
        self.assertIn('addChunks(746,790,-52,52)',host)
        self.assertEqual(host.count('ground.begin()'),1)
        for mode,marker in [('seed',b'GROUND_SEED_VALIDATED'),('cold',b'GROUND_COLD_SECOND')]:
            raw=self.raw(mode);self.assertIsNone(parse(b'\n'.join(x for x in raw.splitlines() if marker not in x),0,mode,'union'))
            self.assertIsNone(parse(raw.replace(b'slots=3 blocks=53',b'slots=2 blocks=53'),0,mode,'union'))
    def test_naval_stock_shared_ledger(self):
        src=(HERE/'NavalStockStation.java').read_text();ledger=(HERE/'SableLedger.java').read_text()
        host=(HERE/'UnifiedCoreHost.java').read_text()
        for fragment in ('new BlockPos(768,-53,-1024)','ground.verify();ledger.verify();check(expected,false)','slot=ledger.register(rig);ground.verify()','samples==81','++verifySamples==20','ledger.bind(id,slot)','checkBerth()'):
            self.assertIn(fragment,src)
        self.assertIn('!expected.containsValue(slot)',ledger)
        self.assertIn('else if(!naval.ready())',host)
        self.assertIn('addChunks(751,785,-1045,-1003)',host)
        for mode,marker in [('seed',b'NAVAL_SEED_VALIDATED'),('cold',b'NAVAL_COLD_SECOND')]:
            raw=self.raw(mode);self.assertIsNone(parse(b'\n'.join(x for x in raw.splitlines() if marker not in x),0,mode,'union'))
            self.assertIsNone(parse(raw.replace(b'distinct_bodies=3',b'distinct_bodies=2'),0,mode,'union'))
    def test_sub415_exact_common_fixture(self):
        src=(HERE/'SubmarineStockStation.java').read_text()
        original=(ROOT/'tests/submarine-player-host/Submarine415StationEntry.java').read_text()
        for start,end in [('private static final Box[] STATIC','private static final Cell[] HULL'),('private static final Cell[] HULL','private static final Board[] BOARDS')]:
            self.assertEqual(src[src.index(start):src.index(end)],original[original.index(start):original.index(end)])
        self.assertIn('DX=1792,DZ=-1024',src)
        import json,re
        plan=json.loads((HERE.parent/'plan.json').read_text())
        # Every authored station coordinate lies in the existing reserved volume
        # and all 16 translated chunks covered by the original closed ticket set.
        station=next(x for x in plan['stations'] if x['id']=='sub415')
        for line in src.splitlines():
            match=re.search(r'new (Box|Cell|Board)\((-?\d+),(-?\d+),(-?\d+)(?:,(-?\d+),(-?\d+),(-?\d+))?',line)
            if not match:continue
            coords=[tuple(map(int,match.group(i,i+1,i+2))) for i in ([2,5] if match[1]=='Box' else [2])]
            for x,y,z in coords:
                x+=1792;z-=1024
                self.assertTrue(all(lo<=v<=hi for lo,v,hi in zip(station['min'],(x,y,z),station['max'])))
                self.assertTrue(1760<=x<=1823 and -1056<=z<=-993)
        self.assertIn('slot=ledger.register(body)',src)
        self.assertIn('ledger.bind(identity,slot)',src)
        self.assertIn('need(count==17383)',src)
        self.assertIn('need(count==1624)',src)
        self.assertIn('need(elapsed<40)',src)
        self.assertIn('if(elapsed==21)',src)
        self.assertIn('identity.equals(sealedAt.invoke(level,p))',src)
        for mode,marker in [('seed',b'SUB415_SEED_VALIDATED'),('cold',b'SUB415_COLD_VALIDATED')]:
            raw=self.raw(mode);self.assertIsNone(parse(b'\n'.join(x for x in raw.splitlines() if marker not in x),0,mode,'union'))
    def test_naval_refusal_measurement_bound(self):
        src=(HERE/'NavalStockStation.java').read_text()
        for gate in ('rig_identity','rig_hull_state','rig_fuel','rig_controls','settle_bounds','settle_window','settle_depth','actor_scope','foreign_entities','tick_state'):
            self.assertIn('gate="'+gate+'"',src)
        self.assertIn('initial.y-p.y>=1.5',src)
        self.assertIn('p.near(steady,.5,.25)',src)
        self.assertIn('Math.min(999999,n*1000.0)',src)
        raw=b'TLC_UNIFIED_CORE_NAVAL_METRICS tick=120 samples=1 pose=1 dx_mm=10 dz_mm=20 drop_mm=1750 height_mm=10 steady_h_mm=0 steady_v_mm=0'
        self.assertEqual(diagnostics(raw),[raw.decode()])
        self.assertEqual(diagnostics(raw+b'/private/path'),[])
        actor=b'TLC_UNIFIED_CORE_NAVAL_ACTORS count=1 family=item'
        self.assertEqual(diagnostics(actor),[actor.decode()])
        self.assertEqual(diagnostics(actor+b'/private/path'),[])
        self.assertIn('must(found.isEmpty())',src)
        cart=b'TLC_UNIFIED_CORE_CART_TICK_GAP phase=6 prior=101 actual=103 post_prior=100 post_actual=102 same_game_tick=1'
        self.assertEqual(diagnostics(cart),[cart.decode()])
        host=(HERE/'UnifiedCoreHost.java').read_text()
        self.assertIn('level.resetEmptyTime()',host)
        self.assertIn('stage="tick_guard";guard();',host)
        self.assertIn('observed!=lastCartTick+1||cartPosts!=lastCartPosts+1',host)
        self.assertNotIn('idleGaps',host)
        self.assertIsNone(parse(self.raw('seed').replace(b'samples=45 gaps=0',b'samples=45 gaps=9'),0,'seed','union'))
        self.assertIsNone(parse(self.raw('seed').replace(b'samples=45 gaps=0',b'samples=44 gaps=0'),0,'seed','union'))
        self.assertIsNone(parse(self.raw('seed')+b'\n'+raw,0,'seed','union'))
    def test_eleven_export_guard_refuses_before_prefetch(self):
        import contextlib,io,os
        from unittest.mock import patch
        import run_closed
        out=io.StringIO()
        with patch.dict(os.environ,{'TLC_UNIFIED_CORE_EXPORT':'yes'},clear=True),contextlib.redirect_stdout(out):
            with self.assertRaises(RuntimeError):run_closed.gate(None,'union')
        self.assertEqual(out.getvalue(),'TLC_UNIFIED_EXPORT_REFUSED gate=eleven_export_hold\n')
        self.assertEqual(run_closed.TEN_EXPORT_SOURCE,'9d8e43c13b22e82c4435610461a871bf26875a7b')
        self.assertEqual(run_closed.TEN_EXPORT_TRIGGER,'53f2a39c2eaf58eb5ed83d705bb3c448935fa19e')
        self.assertNotEqual(run_closed.UNION_BRANCH,run_closed.TEN_EXPORT_BRANCH)
        text=(HERE/'run_closed.py').read_text()
        self.assertNotIn('from seed_export import',text)
        self.assertNotIn('TLC_UNIFIED_EXPORT_COMPLETE',text)
        self.assertIn("TLC_UNIFIED_CORE_COMPLETE stations=11",text)
    def test_old_ten_trace_not_relabelled(self):
        for mode in ('seed','cold'):
            raw=self.raw(mode).replace(b'chunks=210',b'chunks=178').replace(b'stations=11',b'stations=10').replace(b'slots=3',b'slots=2').replace(b'distinct_bodies=3',b'distinct_bodies=2')
            raw=b'\n'.join(line for line in raw.splitlines() if b'SUB415_' not in line)
            self.assertIsNone(parse(raw,0,mode,'union'))
    def test_habitable_train_zone_and_new_route_receipt(self):
        import json
        import run_closed
        plan=json.loads((ROOT/'lab/playable/unified/plan.json').read_text())
        by={x['id']:x for x in plan['stations']}
        train=(608,991,1016,1031)
        self.assertTrue(by['train']['min'][0]<=train[0]<=train[1]<=by['train']['max'][0])
        self.assertTrue(by['train']['min'][2]<=train[2]<=train[3]<=by['train']['max'][2])
        for station in plan['stations']:
            if station['id']=='train' or station['dimension']!='minecraft:overworld':continue
            self.assertTrue(train[1]<station['min'][0] or train[0]>station['max'][0] or train[3]<station['min'][2] or train[2]>station['max'][2],station['id'])
        host=(HERE/'UnifiedCoreHost.java').read_text()
        self.assertIn('addChunks(608,991,1016,1031)',host)
        self.assertIn('held.size()==210',host)
        self.assertIn('StockTransitWitness.closedPoint',host)
        self.assertIn('StockTransitWitness.closedSableNegative',host)
        self.assertIn('StockTransitWitness.closedForeignNegative',host)
        self.assertIn('TRAIN(4,624,-60,1029,622,-60,1029',(HERE/'StockTransitWitness.java').read_text())
        self.assertEqual(len(run_closed.HABITABLE_SOURCES),2)
        for mode in ('seed','cold'):
            raw=self.raw(mode);self.assertIsNotNone(parse(raw,0,mode,'union'))
            self.assertIsNone(parse(b'\n'.join(x for x in raw.splitlines() if b'HABITABLE_TRANSIT' not in x),0,mode,'union'))
            self.assertIsNone(parse(raw.replace(b'chunks=210',b'chunks=178'),0,mode,'union'))
    def test_exact_eleven_gate_and_private_helper_pin(self):
        import os
        from unittest.mock import patch
        import run_closed
        raw=(HERE/'run_export_eleven.py').read_bytes()
        self.assertEqual(raw.count(b'ACTIVATION=False'),1)
        self.assertEqual(hashlib.sha256(raw).hexdigest(),run_closed.EXPORT_HELPER_PIN)
        active=run_closed.activate_export_helper(raw)
        self.assertEqual(hashlib.sha256(active).hexdigest(),run_closed.EXPORT_HELPER_ACTIVE_PIN)
        self.assertEqual(active,raw.replace(b'ACTIVATION=False',b'ACTIVATION=True'))
        with self.assertRaises(RuntimeError):run_closed.activate_export_helper(raw+b'\n')
        with tempfile.TemporaryDirectory() as td:
            temp=Path(td).resolve();lab=temp/'tlc-unified-core.fixture';lab.mkdir()
            env={'TLC_UNIFIED_CORE_ARMED':'yes','TLC_UNIFIED_ELEVEN_EXPORT':'yes','GITHUB_ACTIONS':'true',
              'RUNNER_ENVIRONMENT':'github-hosted','RUNNER_OS':'Linux','GITHUB_REPOSITORY':'Braoux/Minecraft---The-Lost-Civilization',
              'GITHUB_ACTOR':'Braoux','GITHUB_TRIGGERING_ACTOR':'Braoux','GITHUB_RUN_ATTEMPT':'1','GITHUB_EVENT_NAME':'push',
              'GITHUB_REF':run_closed.ELEVEN_EXPORT_BRANCH,'TLC_UNIFIED_CORE_SOURCE':'a'*40,'GITHUB_SHA':'b'*40,'RUNNER_TEMP':str(temp)}
            def git(*args):
                if args==('rev-parse','HEAD'):return 'b'*40
                if args==('rev-list','--parents','-n1','HEAD'):return 'b'*40+' '+'a'*40
                if args[0]=='diff-tree':return 'A\t'+run_closed.ELEVEN_EXPORT_WORKFLOW
                if args==('status','--porcelain'):return ''
                raise AssertionError(args)
            with patch.dict(os.environ,env,clear=True),patch.object(run_closed.os,'getuid',return_value=1000),patch.object(run_closed.c,'git',side_effect=git),patch.object(run_closed,'_EXPORT_AUTHORITY',None),patch.object(run_closed,'stage','gate'):
                # New habitable seed cannot reuse historical eleven export authority.
                with self.assertRaises(RuntimeError):run_closed.gate(lab,'union')
                self.assertIsNone(run_closed._EXPORT_AUTHORITY)
                self.assertFalse(run_closed.export_authorized(object(),lab))
                with self.assertRaises(RuntimeError):run_closed.load_export_helper(lab,object())
                self.assertEqual(list(lab.iterdir()),[])
                with patch.dict(os.environ,{'TLC_UNIFIED_ELEVEN_EXPORT':'','GITHUB_REF':run_closed.UNION_BRANCH}),patch.object(run_closed.c,'git',side_effect=lambda *a:'A\t'+run_closed.UNION_WORKFLOW if a[0]=='diff-tree' else git(*a)):
                    run_closed.gate(lab,'union')
                    self.assertIsNone(run_closed._EXPORT_AUTHORITY)
    def test_exact_joint_gate_distinct_authority_and_helper(self):
        import os
        from unittest.mock import patch
        import run_closed
        raw=(HERE/'run_export_joint.py').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),run_closed.JOINT_HELPER_PIN)
        active=run_closed.activate_joint_export_helper(raw)
        self.assertEqual(hashlib.sha256(active).hexdigest(),run_closed.JOINT_HELPER_ACTIVE_PIN)
        with self.assertRaises(RuntimeError):run_closed.activate_joint_export_helper((HERE/'run_export_eleven.py').read_bytes())
        with tempfile.TemporaryDirectory() as td:
            temp=Path(td).resolve();lab=temp/'tlc-unified-core.fixture';lab.mkdir()
            env={'TLC_UNIFIED_CORE_ARMED':'yes','TLC_UNIFIED_JOINT_EXPORT':'yes','GITHUB_ACTIONS':'true',
              'RUNNER_ENVIRONMENT':'github-hosted','RUNNER_OS':'Linux','GITHUB_REPOSITORY':'Braoux/Minecraft---The-Lost-Civilization',
              'GITHUB_ACTOR':'Braoux','GITHUB_TRIGGERING_ACTOR':'Braoux','GITHUB_RUN_ATTEMPT':'1','GITHUB_EVENT_NAME':'push',
              'GITHUB_REF':run_closed.JOINT_EXPORT_BRANCH,'TLC_UNIFIED_CORE_SOURCE':'a'*40,'GITHUB_SHA':'b'*40,'RUNNER_TEMP':str(temp)}
            def git(*args):
                if args==('rev-parse','HEAD'):return 'b'*40
                if args==('rev-list','--parents','-n1','HEAD'):return 'b'*40+' '+'a'*40
                if args[0]=='diff-tree':return 'A\t'+run_closed.JOINT_EXPORT_WORKFLOW
                if args==('status','--porcelain'):return ''
                raise AssertionError(args)
            with patch.dict(os.environ,env,clear=True),patch.object(run_closed.os,'getuid',return_value=1000),patch.object(run_closed.c,'git',side_effect=git),patch.object(run_closed,'_EXPORT_AUTHORITY',None),patch.object(run_closed,'stage','gate'):
                run_closed.gate(lab,'union');authority=run_closed._EXPORT_AUTHORITY[0]
                self.assertFalse(run_closed.export_authorized(authority,lab))
                with patch.object(run_closed,'stage','final'):
                    self.assertTrue(run_closed.export_authorized(authority,lab))
                    self.assertFalse(run_closed.export_authorized(object(),lab))
                    self.assertFalse(run_closed.export_authorized(authority,lab/'other'))
                    with patch.dict(os.environ,{'GITHUB_REF':run_closed.ELEVEN_EXPORT_BRANCH}):
                        self.assertFalse(run_closed.export_authorized(authority,lab))
                self.assertEqual(list(lab.iterdir()),[])
if __name__=='__main__':unittest.main()

