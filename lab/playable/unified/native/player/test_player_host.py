"""Static source/pin contract tests; no client or server execution."""
import hashlib, pathlib, re, sys, unittest
root=pathlib.Path(__file__).resolve().parent
base=root.parents[4]
host=(root/'UnifiedPlayerHost.java').read_text()
stations=(root/'UnifiedPlayerStations.java').read_text()
pins=(root/'PlayerPins.java').read_text()
escape=(root/'EmergencyEscape.java').read_text()
sys.path[:0]=[str(base/'lab/playable/unified/native'),str(base/'lab/playable/unified/client')]
import closed_pack, union_profile, client_candidate as c
class HostTests(unittest.TestCase):
    def test_existing_shared_sources_exact(self):
        for name,expected in {'TransitSafety.java':'95887aee932e8450258bace9bccfedd3c9e93c19227c4692c70f1511c516c49e','SessionJournal.java':'4fd964318400210f270ebf21fceaa54a7268bec70d12df9c97cdd32c820b9d15'}.items():
            self.assertEqual(hashlib.sha256((root.parent/name).read_bytes()).hexdigest(),expected)
            self.assertFalse((root/name).exists())
        self.assertNotIn('ee496cf31c266628099691e324d90650a2ab28f4',host)
        self.assertIn('TLC_NATIVE_PLAYER_2',host)

    def test_double_lock(self):
        for s in (host,stations):self.assertEqual(s.count('ACTIVATION=false;'),1)
        self.assertIn('if(ACTIVATION&&Boolean.getBoolean(P+"armed"))',host)
        self.assertNotIn('compile_host(',host)
    def test_seal(self):
        for needle in ('Path.of("/data/play")','server.getWorldPath(LevelResource.ROOT)','privateDirectory(ROOT)','privateDirectory(REPORT)','marker=ROOT.resolve(".tlc-native-player-seal")','worldId=v4(value("world"))','sessionId=v4(value("session"))','railId=v4(line[7].strip())','value("exportSchema")','value("exportSource")','value("exportRun")','value("exportProof")','TLC_NATIVE_PLAYER_2'):
            self.assertIn(needle,host)
        self.assertNotIn('railId=c.getUUID',host)
    def test_pin_exact_pack(self):
        for name,data in closed_pack.build().items():
            self.assertIn('Map.entry("'+name+'","'+hashlib.sha256(data).hexdigest()+'")',pins)
        self.assertIn('exactFiles(closed,PlayerPins.PACK.keySet())',host)
        self.assertIn('List.of("file/tlc_unified_closed")',host)
    def test_pin_exact_mods(self):
        entries,_=union_profile.profile()
        self.assertEqual(len(entries),9)
        for name,entry in entries.items():
            self.assertIn('Map.entry("'+name+'","'+entry['hashes']['sha512']+'")',pins)
        self.assertIn('exactFiles(mods,namesOnDisk)',host)
        self.assertIn('value("hostSha256")',host)
    def test_client_profile_matches_589(self):
        entries,_=union_profile.profile()
        sodium={'path':'mods/'+c.FILENAME,'fileSize':c.PUBLISHED_SIZE,'hashes':c.PUBLISHED_HASHES,
        'env':{'client':'required','server':'unsupported'},'downloads':[c.URL]}
        i=c.lock(entries,sodium);i.update(name='TLC — Laboratoire unifié (préqualification)',versionId='tlc-unified-player-0.1.0',summary='10 stations natives; client à qualifier')
        self.assertIn(hashlib.sha256(c.pack_bytes(i)).hexdigest(),pins)
    def test_secure_whitelist(self):
        for needle in ('"127.0.0.1".equals(p.serverIp)','"127.0.0.1".equals(server.getLocalIp())','server.usesAuthentication()&&server.enforceSecureProfile()','p.onlineMode&&p.enforceSecureProfile&&p.enforceWhitelist','server.getMaxPlayers()==4','ps.getOps().getUserList().length==0','server.getDefaultGameType()==GameType.ADVENTURE','p.forceGameMode','actualWhitelist().equals(expectedWhitelist)','playersAllowed()'):
            self.assertIn(needle,host)
        self.assertNotIn('setUsingWhiteList(',host)
    def test_owner_routes(self):
        self.assertIn('stations.onRightClick(event)',host)
        self.assertIn('TransitSafety.transfer(level,p,found.from,found.to',stations)
        self.assertNotIn('teleportTo(',host)
        self.assertNotIn('teleportTo(',stations)
        self.assertNotIn('performPrefixedCommand',host)
        self.assertNotIn('performPrefixedCommand',stations)
    def test_native_spawn_after_readback(self):
        self.assertLess(host.index('stable=fixtures?stable+1:0'),host.index('level.setDefaultSpawnPos'))
        self.assertLess(host.index('SessionJournal.open('),host.index('TLC_NATIVE_PLAYER_READY'))
        self.assertIn('stations.fixture(UnifiedPlayerStations.Station.CREATE,true)',host)
        self.assertIn('stations.fixture(UnifiedPlayerStations.Station.RAIL,true)',host)
    def test_protect_players_and_other_stations(self):
        self.assertIn('add(HUB);add(CREATE);add(RAIL)',host)
        self.assertIn('if(!actor(event.getEntity())){event.setCanceled(true);return;}',host)
        for needle in ('bus.addListener(this::attack)','bus.addListener(this::breakBlock)','bus.addListener(this::place)','bus.addListener(this::entitySpecific)','stationReady(UnifiedPlayerStations.Station.RAIL)&&target.level()==level'):
            self.assertIn(needle,host)
    def test_real_reports_only(self):
        self.assertIn('SessionJournal.Event.valueOf(event.name())',host)
        self.assertIn('SessionJournal.Outcome.valueOf(outcome.name())',host)
        self.assertIn('stations.pendingReset()||stations.faulted()?SessionJournal.EndReason.ERROR',host)
        self.assertIn('if(!ACTIVATION||e.getLevel()!=level',stations)
        self.assertIn('TransitSafety.auth(level,p)',stations)
        self.assertNotIn('SessionJournal.Event.CREATE_ENTER',host)
    def test_local_reset_guards(self):
        self.assertIn('!loaded(CREATE_BOX)',stations)
        self.assertIn('!loaded(HALO)',stations)
        self.assertIn('stable>=3',stations)
        self.assertIn('cart(true)==c',stations)
        self.assertEqual(stations.count('.pull('),2)
        for needle in ('performPrefixedCommand','setBlock(','addFreshEntity(','.discard('):
            self.assertNotIn(needle,stations)
    def test_safe_failure(self):
        self.assertIn('if(bound){\n            for(var p:List.copyOf',host)
        self.assertIn('if(!ready||!allowed(p)||!EmergencyEscape.insideEnvelope(p))',host)
        self.assertIn('!stations.faulted()',host)
        self.assertIn('found.reset!=null&&(failed||',stations)
    def test_degraded_rail_does_not_gate_create(self):
        startup=host[host.index('if(!ready){'):host.index('}else{\n                must(actualWhitelist()')]
        fixtures=startup[startup.index('boolean fixtures='):startup.index('stable=fixtures')]
        self.assertIn('Station.CREATE,true',fixtures)
        self.assertNotIn('Station.RAIL,true',fixtures)
        self.assertIn('TLC_NATIVE_PLAYER_READY stations=1 rail_degraded=1',startup)
        self.assertNotIn('!loaded(RAIL)',startup)
    def test_midlane_exact_recovery(self):
        m=stations[stations.index('private boolean resetRail()'):stations.index('private enum Request')]
        self.assertNotIn('c.getX()<219',m)
        self.assertNotIn('c.getX()>224',m)
        self.assertIn('!loaded(HALO)',m)
        self.assertIn('entities.size()!=1',m)
        self.assertIn('c.getDeltaMovement().lengthSqr()>MAX_IDLE_SPEED_SQUARED',m)
        self.assertIn('startPowered()!=powered||level.hasNeighborSignal(START)!=powered',m)
        self.assertIn('cart(true)==c',m)
    def test_position_is_not_authentication(self):
        auth=host[host.index('private boolean identityAllowed('):host.index('private boolean inStation(')]
        self.assertNotIn('TransitSafety.inside(',auth)
        self.assertIn('playersAllowed()',host)
        self.assertIn('allMatch(this::identityAllowed)',host)
        self.assertIn('identityAllowed(player)&&player.connection.isAcceptingMessages()',host)
        self.assertIn('&&allowed(p)&&inStation(p)',host)
        recovery=host[host.index('private void recover('):host.index('private boolean actor(')]
        self.assertIn('p.connection.disconnect',recovery)
        self.assertNotIn('server.halt',recovery)
    def test_explicit_emergency_separate(self):
        for needle in ('p.isShiftKeyDown()', 'TransitSafety.auth(level,p)', 'insideEnvelope(p)', 'ownerHubReady','TransitSafety.safe(level,target,p,p.getBoundingBox().move','p.position().distanceToSqr(at)>1e-12','p.resetFallDistance()'):
            self.assertIn(needle,escape)
        self.assertIn('new AABB(-512,-64,-512,512,320,512)',escape)
        self.assertIn('reason=journal_unavailable',host)
        self.assertIn('reason=outside_schema',host)
        self.assertNotIn('SessionJournal.Event',escape)
        self.assertNotIn('journal.record',host[host.index('private void recover('):host.index('private boolean actor(')])
    def test_off_platform_fall_safety_and_no_test_claim(self):
        m=host[host.index('private void emergencyFall('):host.index('private boolean actor(')]
        for needle in ('admitted(level)','allowed(p)','!inStation(p)','EmergencyEscape.insideEnvelope(p)','DamageTypes.FALL','setNewDamage(0)'):
            self.assertIn(needle,m)
        self.assertNotIn('record(',m)
if __name__=='__main__':unittest.main()
