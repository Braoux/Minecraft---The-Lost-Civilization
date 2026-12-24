"""Portable read-only regression checks for the inactive source lot."""
import pathlib
import unittest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[5]
POLICY = (HERE / "VehicleInteractionPolicy.java").read_text()
GATE = (HERE / "NativeVehiclePayloadGate.java").read_text()


class InactiveSource(unittest.TestCase):
    def test_owner_guards(self):
        for token in ("owner.live(level)", "owner.admitted(p)", "owner.stockId(kind)",
                      "owner.operator(kind)", "owner.landingQualified(kind)",
                      "owner.nativePacketHooksReady(kind)", "owner.motionEnvelopeReady(kind)",
                      "owner.menuGuardReady(", "owner.safeDismount(", "instanceof FakePlayer",
                      "GameType.ADVENTURE", "usesAuthentication()", "enforceSecureProfile()",
                      "isWhiteListed(", "getOps().getUserList().length!=0",
                      "isSameThread()", "level.getEntity(e.getUUID())!=e"):
            self.assertIn(token, POLICY)

    def test_no_native_mutators(self):
        for token in (".startRiding(", ".stopRiding(", ".setBlock(", ".addFreshEntity(",
                      ".setDeltaMovement(", ".teleport", ".setEngineTarget(", ".setEnabled(",
                      ".registerMessage(", ".sendToServer(", ".invoke(", ".handle("):
            self.assertNotIn(token, POLICY + GATE)

    def test_exact_native_dispatch(self):
        for token in ("type==PilotInputMessage.class", "type==EnginePowerMessage.class",
                      "type==SeatChangeMessage.class", "type==InventoryRequest.class",
                      "type==CommandMessage.class", "CommandMessage.Key.DISMOUNT",
                      "Modifier.isFinal", "return false;", "msg.targetAngle()",
                      "msg.engine()", "msg.keys()", "msg.cap()"):
            self.assertIn(token, GATE)
        for token in ("type==CollisionMessage.class", "type==FireMessage.class", "Key.BOOST"):
            self.assertNotIn(token, GATE)

    def test_ground_source_geometry(self):
        source = (ROOT / "tests/ground-player-host/src/prepare/java/GroundPlan.java").read_text()
        for cell, block in (("1,3,1", "create:white_seat"), ("0,0,1", "simulated:white_portable_engine"),
                            ("1,3,3", "minecraft:lever"), ("1,3,0", "simulated:steering_wheel")):
            self.assertIn(f'new Cell({cell},"{block}', source)
            self.assertIn(f"new BlockPos({cell})", POLICY)
        for token in ("stockCoal(p.getMainHandItem(),1)", "brakes(rig)", "seatedDriver(p,rig)", "SeatBlock.getLeashed"):
            self.assertIn(token, POLICY)

    def test_air_naval_source(self):
        native = ROOT / "lab/playable/unified/native"
        air = (native / "AirStockStation.java").read_text()
        naval = (native / "NavalStockStation.java").read_text()
        for name in ("immersive_aircraft:biplane", "immersive_aircraft:airship"):
            self.assertIn(name, air)
            self.assertIn(name, POLICY)
        self.assertIn("ANCHOR=O.offset(-9,3,-3)", naval)
        self.assertIn("center.offset(O.offset(-7,4,4).subtract(ANCHOR))", naval)
        self.assertIn("BOAT_ENGINE=new BlockPos(2,1,7)", POLICY)
        self.assertIn("menu.pos.equals(pos)", POLICY)

    def test_refusals(self):
        for token in ("VehicleInputBounds.unit(", "VehicleInputBounds.throttle(",
                      "VehicleInputBounds.steering(", "VehicleInputBounds.helmMask(",
                      "VehicleInputBounds.throttleCap(", "VehicleInputBounds.stoppedDismount(",
                      "e.getPassengerInSeat(seat)==null", "nativeBoatDriver(e,p,seat)", "seat.getControllingPassenger()==p", "world.distanceToSqr(eye)<=16",
                      "Sable.HELPER.getVehicleSubLevel(p)==rig", "getChunkNow("):
            self.assertIn(token, POLICY)
        for unsupported in ("SUBMARINE", "CREW120", "TRAIN"):
            self.assertNotIn(unsupported, POLICY)


if __name__ == "__main__":
    unittest.main()
