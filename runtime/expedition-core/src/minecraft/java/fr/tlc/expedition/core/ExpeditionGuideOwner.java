package fr.tlc.expedition.core;

import java.util.Objects;
import java.util.Set;
import com.mojang.brigadier.CommandDispatcher;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;

/**
 * Opt-in native lifecycle for the signed personal expedition guides.
 * No event hook, automatic registration, configuration file, world write,
 * player scan or command exposed to configure the selection.
 *
 * A trusted future server owner must retain the returned handle and retire it
 * before replacing the dispatcher, changing the scope, or stopping the server.
 * A retired dispatcher retains inert command nodes until replacement.
 */
public final class ExpeditionGuideOwner implements AutoCloseable {
    public enum Guide { SAFETY, HELD_MAPS, CAMP }

    // Exact roots of the native guide implementations. Preflight all
    // selected roots before registration; never merge with an existing literal.
    private static final String SAFETY_ROOT="tlc-secours", MAPS_ROOT="tlc-cartes", CAMP_ROOT="tlc-camp";
    private final ServerLevel level;
    private final MinecraftServer server;
    private final CommandDispatcher<CommandSourceStack> dispatcher;
    private final Set<Guide> selected;
    private ExpeditionSafetyGuide safety;
    private HeldMapComparisonGuide maps;
    private SignedCampGuide camp;
    private boolean closed;

    private ExpeditionGuideOwner(ServerLevel level,
            CommandDispatcher<CommandSourceStack> dispatcher, Set<Guide> selected){
        this.level=Objects.requireNonNull(level);
        this.server=level.getServer();
        this.dispatcher=Objects.requireNonNull(dispatcher);
        this.selected=Set.copyOf(selected);
    }

    /**
     * Explicit trusted-owner invocation only, on the server thread and against
     * the exact active dispatcher. Empty selection is not an implicit default:
     * use no handle when no guide is wanted. This method has no caller yet.
     */
    public static ExpeditionGuideOwner installSelected(ServerLevel level,
            CommandDispatcher<CommandSourceStack> dispatcher, Set<Guide> selected){
        var owner=new ExpeditionGuideOwner(level,dispatcher,selected);
        if(owner.selected.isEmpty()||!owner.current())
            throw new IllegalStateException("expedition guide scope refused");
        if((owner.selected.contains(Guide.SAFETY)&&dispatcher.getRoot().getChild(SAFETY_ROOT)!=null)
            ||(owner.selected.contains(Guide.HELD_MAPS)&&dispatcher.getRoot().getChild(MAPS_ROOT)!=null)
            ||(owner.selected.contains(Guide.CAMP)&&dispatcher.getRoot().getChild(CAMP_ROOT)!=null))
            throw new IllegalStateException("expedition guide root occupied");

        try{
            // Construct every selected guide before allowing any registration.
            // Each child retains its existing signed request and actor guards.
            if(owner.selected.contains(Guide.SAFETY))owner.safety=new ExpeditionSafetyGuide(level);
            if(owner.selected.contains(Guide.HELD_MAPS))owner.maps=new HeldMapComparisonGuide(level);
            if(owner.selected.contains(Guide.CAMP))owner.camp=new SignedCampGuide(level);
            if(owner.safety!=null)owner.safety.register(dispatcher);
            if(owner.maps!=null)owner.maps.register(dispatcher);
            if(owner.camp!=null)owner.camp.register(dispatcher);
            if(!owner.current())throw new IllegalStateException("expedition guide scope changed");
            return owner;
        }catch(RuntimeException|LinkageError failure){
            // Brigadier has no public atomic unregistration. If an install only
            // partly succeeds, close all children, including the one whose
            // registration raised. Retained literals must stay inert; recover
            // only with a fresh dispatcher, never by replacing existing nodes.
            try{owner.close();}
            catch(RuntimeException|LinkageError cleanup){failure.addSuppressed(cleanup);}
            throw failure;
        }
    }

    private boolean current(){
        return !closed&&server.isSameThread()&&server.isDedicatedServer()
            &&server.usesAuthentication()&&server.enforceSecureProfile()
            &&server.getLevel(level.dimension())==level
            &&server.getCommands().getDispatcher()==dispatcher;
    }

    /**
     * Owner-side optional guard while retaining the handle. False retires a
     * stale scope permanently; does not install or reactivate any command.
     * This is not a player route and must be called on the server thread.
     */
    public boolean retainIfCurrent(){
        requireThread();
        if(current())return true;
        close();
        return false;
    }

    private void requireThread(){
        if(!server.isSameThread())throw new IllegalStateException("expedition guide owner thread required");
    }

    @Override public void close(){
        requireThread();
        if(closed)return;
        closed=true;
        try{
            if(safety!=null)safety.close();
        }finally{
            try{
                if(maps!=null)maps.close();
            }finally{
                try{
                    if(camp!=null)camp.close();
                }finally{
                    safety=null;
                    maps=null;
                    camp=null;
                }
            }
        }
    }
}
