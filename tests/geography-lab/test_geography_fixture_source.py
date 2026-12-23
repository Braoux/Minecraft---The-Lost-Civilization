"""Static source guard checks only; no Java/Minecraft runtime or player proof."""
from pathlib import Path
import unittest
S=(Path(__file__).parent/'GeographyFixture.java').read_text()
class Guards(unittest.TestCase):
    def test_inactive(self):
        self.assertIn('ACTIVATION_REVIEWED=false',S)
        self.assertIn('ACTIVATION_REVIEWED&&!quarantined',S)
        self.assertNotIn('EVENT_BUS',S)
    def test_identity(self):
        for s in ('player instanceof FakePlayer','player.getServer()!=s','player.connection==null','GameType.ADVENTURE','getPlayer(player.getUUID())!=player','isWhiteListed(player.getGameProfile())','!Double.isFinite(player.getX())'):
            self.assertIn(s,S)
    def test_empty_target(self):
        self.assertIn('if(!plain(l,target,Blocks.AIR))return false;',S)
        self.assertIn('l.getBlockEntity(p)==null',S)
        self.assertIn('target.getX()+1,target.getY()+1,target.getZ()+1',S)
        self.assertIn('getEntities((Entity)null,box,e->true).isEmpty()',S)
        self.assertIn('if(x!=-8||!targetClear(l,target))return Result.REFUSED;',S)
    def test_exact_button_stock(self):
        self.assertIn('minecraft:stone_button[face=floor,facing=north,powered=false]',S)
        self.assertIn('plain(l,clicked.below(),Blocks.STONE_BRICKS)',S)
        self.assertIn('minecraft:barrel[facing=up,open=false]',S)
        self.assertIn('for(int i=1;i<barrel.getContainerSize();i++)if(!barrel.getItem(i).isEmpty())return false;',S)
        self.assertIn('if(x==-4&&plain(l,target,Blocks.OAK_PLANKS)&&stock(barrel,true))return Result.CONFLICT;',S)
    def test_quarantine_order(self):
        seed=S.split('public static UUID prepare',1)[1].split('public enum Result',1)[0]
        self.assertLess(seed.index('quarantined=true'),seed.index('l.setBlock'))
        self.assertLess(seed.index('getSharedSpawnPos'),seed.index('quarantined=false'))
        click=S.split('public static Result interact',1)[1]
        self.assertLess(click.index('targetClear(l,target)'),click.index('quarantined=true'))
        self.assertLess(click.index('quarantined=true'),click.index('l.setBlock'))
        self.assertLess(click.index('l.setBlock'),click.index('barrel.setItem'))
        self.assertLess(click.index('stock(barrel,false)'),click.index('quarantined=false'))
        self.assertNotIn('finally',click)
        self.assertNotIn('catch',click)
if __name__=='__main__':unittest.main()
