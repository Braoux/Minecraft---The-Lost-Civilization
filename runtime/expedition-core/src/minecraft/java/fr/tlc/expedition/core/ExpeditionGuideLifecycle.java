package fr.tlc.expedition.core;

import java.util.Objects;
import java.util.Set;
import com.mojang.brigadier.CommandDispatcher;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.neoforged.neoforge.event.level.LevelEvent;
import net.neoforged.neoforge.event.server.ServerStoppingEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * Explicit future server-host lifecycle for the existing signed personal
 * guides. Disabled on construction. No @Mod, event subscription, automatic
 * initial selection, reload reinstallation, world write or storage.
 *
 * Only a trusted exact server host may call these methods on its server
 * thread. Receiving a NeoForge event alone does not grant setup authority.
 */
public final class ExpeditionGuideLifecycle implements AutoCloseable {
    private final MinecraftServer server;
    private ExpeditionGuideOwner owner;
    private ServerLevel level;
    private CommandDispatcher<CommandSourceStack> dispatcher;
    private boolean terminated;

    public ExpeditionGuideLifecycle(MinecraftServer server){
        this.server=Objects.requireNonNull(server);
        requireThread();
    }

    private void requireThread(){
        if(!server.isSameThread())throw new IllegalStateException("guide lifecycle server thread required");
    }
    private boolean exactScope(){
        return !terminated&&level!=null&&dispatcher!=null
            &&server.isDedicatedServer()&&server.usesAuthentication()&&server.enforceSecureProfile()
            &&level.getServer()==server&&server.getLevel(level.dimension())==level
            &&server.getCommands().getDispatcher()==dispatcher;
    }

    /** Explicit owner decision only. Never called by an event handler here.
     * The level is independently selected by the host, not by any player.
     * Existing selections must be retired; a changed dispatcher must first
     * become the exact active server dispatcher. No fallback or node merging. */
    public void enable(ServerLevel selectedLevel,Set<ExpeditionGuideOwner.Guide> selectedGuides){
        requireThread();
        if(terminated||owner!=null)throw new IllegalStateException("guide lifecycle selection refused");
        Objects.requireNonNull(selectedLevel);
        Set<ExpeditionGuideOwner.Guide> selection=Set.copyOf(selectedGuides);
        if(selection.isEmpty()||selectedLevel.getServer()!=server)
            throw new IllegalStateException("guide lifecycle scope refused");
        final boolean scope;
        try{
            level=selectedLevel;
            dispatcher=server.getCommands().getDispatcher();
            scope=exactScope();
        }catch(RuntimeException|LinkageError failure){
            quarantine(failure);throw failure;
        }
        // An ordinary negative scope test has not attempted registration.
        if(!scope){retire();throw new IllegalStateException("guide lifecycle scope refused");}
        try{
            owner=ExpeditionGuideOwner.installSelected(level,dispatcher,selection);
        }catch(RuntimeException|LinkageError failure){
            // installSelected may throw before it returns the owner handle,
            // even after creating a retained command node. Never infer that
            // owner==null means the active dispatcher has no such root.
            quarantine(failure);throw failure;
        }
        // A normal scope mismatch retires reversibly; a thrown reconciliation
        // is quarantined by reconcile itself, including internal close errors.
        if(!reconcile())throw new IllegalStateException("guide lifecycle scope changed");
    }

    /** Explicit disable / before host scope change. Does not unregister or
     * replace a Brigadier node. The same dispatcher may remain unsuitable for
     * any new installation because retired nodes are intentionally inert. */
    public void disable(){requireThread();retire();}

    /**
     * Trusted host invokes synchronously BEFORE a reload/replacement of the
     * active Commands object/dispatcher (or a change of security scope).
     * RegisterCommandsEvent alone has no exact server binding and may occur
     * when the replacement dispatcher is not yet active. Do not register on
     * that event or infer activation from it. This hook retires only.
     */
    public void beforeDispatcherReplacement(MinecraftServer exactServer){
        if(exactServer!=server)return;
        requireThread();retire();
    }

    /** Forward only from a trusted native server event subscriber. Reconcile
     * on every actual tick of this server; never enable after reload. */
    public void afterServerTick(ServerTickEvent.Post event){
        if(event==null||event.getServer()!=server)return;
        requireThread();reconcile();
    }

    /** The selected exact server level is unloading; other levels are inert. */
    public void onLevelUnload(LevelEvent.Unload event){
        if(event==null||level==null||event.getLevel()!=level)return;
        requireThread();retire();
    }

    /** ServerStoppingEvent is the owning server's final shutdown boundary,
     * not the beginning of a new selection. Another server cannot revoke it. */
    public void onServerStopping(ServerStoppingEvent event){
        if(event==null||event.getServer()!=server)return;
        close();
    }

    private boolean reconcile(){
        if(owner==null)return false;
        try{
            if(exactScope()&&owner.retainIfCurrent())return true;
        }catch(RuntimeException|LinkageError failure){
            // retainIfCurrent may have already closed its owning handle and
            // then failed. Outer cleanup alone cannot prove all nodes inert.
            quarantine(failure);throw failure;
        }
        retire();return false;
    }

    /** Irreversible uncertainty latch. Trusted caller MUST quarantine the
     * main dispatcher before any further use (or stop this server context);
     * neither a null handle nor a successfully returned cleanup proves that
     * partially installed roots are gone or safe. No implicit retry. */
    private void quarantine(Throwable failure){
        terminated=true;
        try{retire();}
        catch(RuntimeException|LinkageError cleanup){
            if(cleanup!=failure)failure.addSuppressed(cleanup);
        }
    }

    private void retire(){
        var old=owner;
        // The host handle is disabled before any close call; nothing is
        // reinstalled or silently retained when a close fails.
        owner=null;level=null;dispatcher=null;
        if(old!=null){
            try{old.close();}
            catch(RuntimeException|LinkageError failure){
                terminated=true;throw failure;
            }
        }
    }

    /** Terminal for this server instance. Idempotent on its server thread. */
    @Override public void close(){
        requireThread();terminated=true;retire();
    }
}
