import json
from pathlib import Path
import unittest

HERE=Path(__file__).resolve().parent
GATE=(HERE/'GroundControlAdapter.java').read_text()
MIXIN=(HERE/'SteeringWheelGuardMixin.java').read_text()
HOST=(HERE/'UnifiedPlayerHost.java').read_text()
STOCK=(HERE/'StockPlayerAccess.java').read_text()
READ=(HERE/'StockReadback.java').read_text()
WITNESS=(HERE/'GroundSteeringWitness.java').read_text()

class Source(unittest.TestCase):
    def test_explicit_locks(self):
        for lock in ('GROUND_CONTROLS_ACTIVE','NATIVE_HOOK_PROVEN','MENU_PROVEN','MOTION_AND_EXIT_PROVEN'):
            self.assertIn('private static final boolean '+lock+'=false;',GATE)
        self.assertIn('private static final boolean ACTIVATION=false;',HOST)
        self.assertIn('private static final boolean STOCK_ROUTES_ACTIVE=false;',STOCK)
    def test_mixin(self):
        cfg=json.loads((HERE/'tlc_ground_control.mixins.json').read_text())
        self.assertEqual(cfg['server'],['SteeringWheelGuardMixin'])
        self.assertTrue(cfg['required'])
        self.assertEqual(cfg['injectors']['defaultRequire'],1)
        for t in ('@At("HEAD")','cancellable=true,require=1,expect=1,allow=1,remap=false',
                  'handle(Lfoundry/veil/api/network/handler/ServerPacketContext;)V',
                  'if(GroundControlAdapter.cancelSteering','ci.cancel()'):
            self.assertIn(t,MIXIN)
        self.assertIn('p.getServer()!=g.level.getServer()',GATE)
        self.assertIn('!g.level.getServer().isSameThread()',GATE)
        self.assertIn('NativeVehiclePayloadGate.steering(g.policy,p,msg)',GATE)
        self.assertIn('config="tlc_ground_control.mixins.json"',(HERE/'neoforge.mods.toml').read_text())
    def test_owner(self):
        self.assertIn('if(station==StockTransitWitness.Station.GROUND)owner.groundTransit(p,enter);',STOCK)
        self.assertLess(STOCK.index('stock transfer postcondition'),STOCK.index('owner.groundTransit(p,enter)'))
        self.assertIn('return ground.id;',READ)
        for t in ('scope.initialStockReady()','scope.exclusivelyInGround(p)','operator=p.getUUID()',
                  'operator.equals(p.getUUID())','stale=true;operator=null','groundControl.invalidate()',
                  'groundControl.close()','StockPlayerAccess.overlaps(StockTransitWitness.Station.GROUND,foreign)'):
            self.assertIn(t,GATE+HOST)
    def test_native_scope(self):
        for t in ('GROUND_CHEST,GROUND_SEAT,GROUND_FUEL,GROUND_BRAKE,GROUND_STEERING','default -> false','policy.groundClick',
                  'MOTION_AND_EXIT_PROVEN','safeDismount(VehicleInteractionPolicy.Vehicle k,ServerPlayer p){return false;}'):
            self.assertIn(t,GATE)
        for t in ('startRiding(', 'stopRiding(', '.setBlock(', '.setDeltaMovement(', '.teleportTo(', '.registerServerbound(', '.sendToServer('):
            self.assertNotIn(t,GATE+MIXIN+WITNESS)
    def test_witness(self):
        for t in ('trustedStockId.equals(b.getUniqueId())','getCenterBlock()','be.targetAngleToUpdate','be.getAngle()',
                  'getAnalogOutputSignalFrom','getOutputSignal()','getReceivedSignal()','"lastServerSteeringSignal"',
                  'Optional.empty()','getChunkNow('):
            self.assertIn(t,WITNESS)
        self.assertNotIn('.getSteeringSignal()',WITNESS)
        sample=WITNESS[WITNESS.index('record Sample'):WITNESS.index('private GroundSteeringWitness')]
        for t in ('UUID','BlockPos','ServerPlayer','Vec3','String'):
            self.assertNotIn(t,sample)

if __name__=='__main__':unittest.main()
