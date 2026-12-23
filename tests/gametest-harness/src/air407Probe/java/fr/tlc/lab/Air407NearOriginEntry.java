package fr.tlc.lab;

import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTestInfo;
import net.minecraft.gametest.framework.GameTestListener;
import net.minecraft.gametest.framework.GameTestRegistry;
import net.minecraft.gametest.framework.GameTestRunner;
import net.minecraft.gametest.framework.RetryOptions;
import net.minecraft.gametest.framework.StructureGridSpawner;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.world.level.block.Rotation;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.server.ServerStartedEvent;

/** Exactly one closed, ordinary dedicated-server GameTest near origin. No players or commands. */
@EventBusSubscriber(modid="tlc_gametest")
public final class Air407NearOriginEntry {
    private Air407NearOriginEntry() {}

    @SubscribeEvent
    public static void onStart(ServerStartedEvent event) {
        if (!Boolean.getBoolean("tlc.qa.air407.nearOrigin")) return;
        if (!(event.getServer() instanceof DedicatedServer server)
                || Boolean.getBoolean("neoforge.gameTestServer")
                || !Boolean.getBoolean("neoforge.enableGameTest")
                || !server.overworld().players().isEmpty()
                || !server.getPlayerList().getPlayers().isEmpty()) {
            throw new IllegalStateException("Air407 dedicated fixture preconditions refused");
        }
        var level=server.overworld();
        var test=GameTestRegistry.findTestFunction("air407nativecontrols").orElseThrow();
        if (!test.structureName().equals("tlc_gametest:air407_reference_pad"))
            throw new IllegalStateException("Air407 exact fixture identity refused");
        var info=new GameTestInfo(test,Rotation.NONE,level,RetryOptions.noRetries());
        info.addListener(new GameTestListener() {
            @Override public void testStructureLoaded(GameTestInfo actual) {
                if (actual != info) throw new IllegalStateException("Unexpected Air407 test");
            }
            @Override public void testAddedForRerun(GameTestInfo old,GameTestInfo other,GameTestRunner runner) {
                throw new IllegalStateException("Air407 retries refused");
            }
            @Override public void testPassed(GameTestInfo actual,GameTestRunner runner) {
                if (actual != info || !actual.hasSucceeded() || !level.players().isEmpty()
                        || !server.getPlayerList().getPlayers().isEmpty()) {
                    server.halt(false);
                    throw new IllegalStateException("Air407 native verdict refused");
                }
                System.out.println("TLC_AIR407_NATIVE_VERDICT passed=1 failed=0");
                server.halt(false);
            }
            @Override public void testFailed(GameTestInfo actual,GameTestRunner runner) {
                System.out.println("TLC_AIR407_NATIVE_VERDICT passed=0 failed=1");
                server.halt(false);
            }
        });
        var grid=new StructureGridSpawner(new BlockPos(0,-59,0),8,false);
        var runner=GameTestRunner.Builder.fromInfo(List.of(info),level).newStructureSpawner(grid).build();
        if (!runner.getTestInfos().equals(List.of(info)))
            throw new IllegalStateException("Air407 exact single-case run refused");
        runner.start();
    }
}
