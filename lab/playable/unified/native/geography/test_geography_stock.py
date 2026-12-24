"""Offline stock source/zone checks; no game, player, trip or build-action proof."""
import hashlib
import json
import re
import unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[4]
SRC=(HERE/"GeographyStockStation.java").read_text()
PLAN=(HERE/"GeographyPlan.java").read_bytes()
ORIGINAL=ROOT/"tests/geography-lab/GeographyPlan.java"
def bounds():
    m=re.search(r"static final int X=(-?\d+),Y=(-?\d+),Z=(-?\d+);",SRC)
    x,y,z=map(int,m.groups())
    n=re.search(r"MIN_X=(-?\d+),MAX_X=(-?\d+),MIN_Z=(-?\d+),MAX_Z=(-?\d+),MAX_Y=(-?\d+);",SRC)
    xmin,xmax,zmin,zmax,ymax=map(int,n.groups())
    return (x+xmin,y-1,z+zmin),(x+xmax,y+ymax,z+zmax)
def intersects(a,b):
    return all(a[0][i]<=b[1][i] and b[0][i]<=a[1][i] for i in range(3))
class GeographyStockTest(unittest.TestCase):
    def test_exact_relative_prior_plan(self):
        raw=ORIGINAL.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),"e161f74699e48fdc4fde6b2be4325752ee348463fde4d06e8c84c192483ec100")
        self.assertEqual(raw.count(b"package fr.tlc.playlab;"),1)
        self.assertEqual(PLAN,raw.replace(b"package fr.tlc.playlab;",b"package fr.tlc.unified;"))
    def test_reserved_subzone_nonoverlap(self):
        doc=json.loads((ROOT/"lab/playable/unified/plan.json").read_text())
        discovery=next(s for s in doc["stations"] if s["id"]=="discovery")
        self.assertIn(123,discovery["issues"])
        self.assertEqual(discovery["dimension"],"minecraft:overworld")
        lo,hi=bounds()
        self.assertTrue(all(discovery["min"][i]<=lo[i]<=hi[i]<=discovery["max"][i] for i in range(3)))
        for s in doc["stations"]:
            if s["id"]!="discovery" and s["dimension"]=="minecraft:overworld":
                self.assertFalse(intersects((lo,hi),(s["min"],s["max"])),s["id"])
        self.assertFalse(intersects((lo,hi),(doc["hub"]["min"],doc["hub"]["max"])))
        # Exact neutral DiscoveryStockStation's full fictional envelope.
        self.assertFalse(intersects((lo,hi),((-1802,-61,1017),(-1782,-58,1034))))
        chunks={(x,z) for x in range(lo[0]>>4,(hi[0]>>4)+1) for z in range(lo[2]>>4,(hi[2]>>4)+1)}
        self.assertEqual(chunks,{(-120,68),(-120,69),(-119,68),(-119,69)})
    def test_no_player_route_or_spawn_mutation(self):
        for forbidden in ("ServerPlayer","InteractionHand","FakePlayer","EVENT_BUS","@SubscribeEvent","setDefaultSpawnPos",
                          ".teleport(",".setGameMode(",".addRegionTicket(",".setChunkForced(",".resetEmptyTime(",".tick()"):
            self.assertNotIn(forbidden,SRC)
        self.assertIn("commonSpawn.equals(level.getSharedSpawnPos())",SRC)
        self.assertIn("no event",SRC.lower())
    def test_exact_closed_scope(self):
        for required in ("Boolean.getBoolean(P+\"armed\")","Set.of(\"seed\",\"cold\")","WORLD.equals(p.levelName)",
            "level.getSeed()==SEED","s.overworld()==level","level.dimension().equals(Level.OVERWORLD)",
            "FlatLevelSource","s.usesAuthentication()","p.onlineMode","p.enforceSecureProfile","ps.getPlayers().isEmpty()",
            "level.players().isEmpty()","p.serverPort==0","127.0.0.1","ps.getWhiteListNames().length==0",
            "ps.getOps().getUserList().length==0","level.getForcedChunks().isEmpty()","file/tlc_unified_closed",
            "!ModList.get().isLoaded(\"tlc_atlas\")","!ModList.get().isLoaded(\"tlc_expedition\")"):
            self.assertIn(required,SRC)
    def test_entity_ready_and_pristine_envelope(self):
        self.assertIn("level.areEntitiesLoaded(c.toLong())",SRC)
        self.assertIn("getChunkNow(c.x,c.z)!=null",SRC)
        self.assertIn("must(entities().isEmpty())",SRC)
        self.assertIn("block(below).equals(Blocks.GRASS_BLOCK.defaultBlockState())",SRC)
        self.assertIn("block(p).equals(Blocks.AIR.defaultBlockState())&&!hasBlockEntity(p)",SRC)
        self.assertIn("want.hasBlockEntity()==hasBlockEntity(p)",SRC)
    def test_seed_quarantine_and_exact_layout(self):
        seed=SRC.split("UUID seed(){",1)[1].split("void cold(",1)[0]
        self.assertLess(seed.index("preflight()"),seed.index("quarantined=true"))
        self.assertLess(seed.index("quarantined=true"),seed.index("setBlock("))
        self.assertLess(seed.index("verifyLayout()"),seed.index("quarantined=false"))
        self.assertLess(seed.index("verifyCart(false)"),seed.index("quarantined=false"))
        self.assertIn("out.size()==490",SRC);self.assertIn("out.size()==494",SRC)
        self.assertIn("new ItemStack(Items.STONE,1)",seed)
        self.assertIn("stock(reserve(-8))&&stock(reserve(-4))",SRC)
        self.assertIn("block(at(-8,1,8)).equals(Blocks.AIR.defaultBlockState())",SRC)
        self.assertIn("block(at(-4,1,8)).equals(Blocks.OAK_PLANKS.defaultBlockState())",SRC)
        self.assertNotIn("barrel.setItem(0,ItemStack.EMPTY)",SRC)
    def test_cold_bind_and_idle_no_world_changes(self):
        cold=SRC.split("void cold(",1)[1]
        for forbidden in (".setBlock(",".setItem(",".setPos(",".addFreshEntity(",".updateNeighborsAt("):
            self.assertNotIn(forbidden,cold)
        self.assertIn("expectedId!=null&&!expectedId.equals(new UUID(0,0))",cold)
        self.assertIn("cartId.equals(c.getUUID())&&level.getEntity(cartId)==c",SRC)
        self.assertIn("!c.isVehicle()&&!c.isPassenger()",SRC)
        self.assertIn("IDLE_SAMPLES=20",SRC)
        self.assertIn("gameTime==lastGameTime+1&&cart.tickCount==lastCartTick+1",cold)
        self.assertIn("if(samples==IDLE_SAMPLES){verifyLayout();verifyCart(true);return true;}",cold)
if __name__=="__main__":unittest.main()
