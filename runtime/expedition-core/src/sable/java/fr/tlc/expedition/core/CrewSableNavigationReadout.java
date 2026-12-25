package fr.tlc.expedition.core;

import dev.ryanhcode.sable.api.sublevel.ServerSubLevelContainer;
import dev.ryanhcode.sable.api.sublevel.SubLevelContainer;
import dev.ryanhcode.sable.companion.math.Pose3d;
import dev.ryanhcode.sable.physics.impl.rapier.RapierPhysicsPipeline;
import dev.ryanhcode.sable.sublevel.ServerSubLevel;
import dev.ryanhcode.sable.sublevel.plot.LevelPlot;
import dev.ryanhcode.sable.sublevel.system.SubLevelPhysicsSystem;
import it.unimi.dsi.fastutil.ints.Int2ObjectArrayMap;
import it.unimi.dsi.fastutil.ints.Int2ObjectMap;
import java.lang.reflect.Field;
import java.lang.reflect.Modifier;
import java.util.Objects;
import java.util.Optional;
import java.util.UUID;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import org.joml.Vector3d;

/** Locked native instrument for an exact current owner's registered body.
 * Neither navigation authority, crew presence, route, piloting, safety,
 * terrain clearance, nor any operation. No registration or output dispatch. */
final class CrewSableNavigationReadout implements AutoCloseable {
    private static final boolean ACTIVATION=false;
    private static final int MAX_REGISTERED_BODIES=1024;
    private static final double MAX_NATIVE_SPEED=1000.0, MAX_RELATIVE_Y=1_000_000.0;
    private static final String SCENE_CLASS="dev.ryanhcode.sable.physics.impl.rapier.RapierPhysicsScene";
    enum Status { DISABLED, REFUSED, UNKNOWN, OBSERVED }

    /** Scalar native rates only, no heading, component vector, position, UUID,
     * absolute altitude or native object. Relative Y is the difference of the
     * native body pose's Y coordinate from this binding's first valid read. */
    record Values(double horizontalSpeed,double signedVerticalSpeed,
                  double angularSpeed,double relativePoseY) {
        @Override public String toString(){return "NavigationValues[redacted]";}
    }
    record Reading(Status status,Optional<Values> values) {
        Reading {
            Objects.requireNonNull(status);Objects.requireNonNull(values);
            if((status==Status.OBSERVED)!=values.isPresent())
                throw new IllegalArgumentException("navigation reading");
        }
        @Override public String toString(){return "NavigationReading[redacted]";}
    }
    private static Reading unavailable(Status status){return new Reading(status,Optional.empty());}

    private final ServerLevel level;
    private final MinecraftServer server;
    private final Thread lane;
    private final UUID session,bodyId;
    private final long epoch;
    private final ServerSubLevel body;
    private final ServerSubLevelContainer container;
    private final LevelPlot plot;
    private final SubLevelPhysicsSystem system;
    private final RapierPhysicsPipeline pipeline;
    private final int runtimeId;
    private final Field pipelineLevelField,activeField,sceneField,sceneHandleField;
    private final Int2ObjectMap<?> active;
    private final Object scene;
    private final long sceneHandle;
    private boolean closed,sampling;
    private long lastTick=-1;
    private Double baselineY;

    /** Future owner independently identifies an exact body/register and trusted
     * current session/epoch, guarantees a server post-physics observation lane,
     * exact provider artifact, and closes BEFORE any removal/recovery/rebind,
     * scene reload or relevant lifecycle change even between observations.
     * No ownership is inferred here, no actual caller supplied. */
    CrewSableNavigationReadout(ServerLevel level,UUID session,long epoch,ServerSubLevel body)
            throws ReflectiveOperationException {
        if(!ACTIVATION)throw new IllegalStateException("navigation readout disabled");
        this.level=Objects.requireNonNull(level);this.server=level.getServer();
        this.lane=Thread.currentThread();this.session=Objects.requireNonNull(session);this.epoch=epoch;
        this.body=Objects.requireNonNull(body);
        if(!server.isSameThread()||!server.isDedicatedServer()||!server.usesAuthentication()
            ||!server.enforceSecureProfile()||epoch<0||session.equals(new UUID(0,0)))
            throw new IllegalArgumentException("navigation scope");
        this.bodyId=Objects.requireNonNull(body.getUniqueId());
        if(bodyId.equals(new UUID(0,0))||session.equals(bodyId))
            throw new IllegalArgumentException("navigation body scope");
        this.runtimeId=body.getRuntimeId();
        if(runtimeId<0)throw new IllegalArgumentException("navigation identity");
        this.container=Objects.requireNonNull(SubLevelContainer.getContainer(level));
        this.plot=Objects.requireNonNull(body.getPlot());
        this.system=Objects.requireNonNull(container.physicsSystem());
        var candidate=system.getPipeline();
        if(candidate==null||candidate.getClass()!=RapierPhysicsPipeline.class)
            throw new IllegalArgumentException("navigation provider");
        this.pipeline=(RapierPhysicsPipeline)candidate;
        this.pipelineLevelField=field(RapierPhysicsPipeline.class,"level",ServerLevel.class,true);
        this.activeField=field(RapierPhysicsPipeline.class,"activeSubLevels",Int2ObjectMap.class,true);
        this.sceneField=RapierPhysicsPipeline.class.getDeclaredField("scene");
        if(sceneField.getDeclaringClass()!=RapierPhysicsPipeline.class
            ||Modifier.isStatic(sceneField.getModifiers())
            ||!SCENE_CLASS.equals(sceneField.getType().getName())||!sceneField.trySetAccessible())
            throw new IllegalAccessException("navigation scene");
        var map=activeField.get(pipeline);
        if(map==null||map.getClass()!=Int2ObjectArrayMap.class)
            throw new IllegalArgumentException("navigation registry");
        this.active=(Int2ObjectMap<?>)map;
        this.scene=Objects.requireNonNull(sceneField.get(pipeline));
        if(scene.getClass()!=sceneField.getType())throw new IllegalArgumentException("navigation scene");
        this.sceneHandleField=field(scene.getClass(),"handle",long.class,true);
        this.sceneHandle=sceneHandleField.getLong(scene);
        if(sceneHandle==0||!live())throw new IllegalArgumentException("navigation identity");
    }
    private static Field field(Class<?> declaring,String name,Class<?> type,boolean isFinal)
            throws ReflectiveOperationException {
        var f=declaring.getDeclaredField(name);
        if(f.getDeclaringClass()!=declaring||f.getType()!=type||Modifier.isStatic(f.getModifiers())
           ||Modifier.isFinal(f.getModifiers())!=isFinal||!f.trySetAccessible())
            throw new IllegalAccessException("navigation field");
        return f;
    }
    private boolean live(){
        if(closed||Thread.currentThread()!=lane)return false;
        try{
            if(!server.isSameThread()||!server.isDedicatedServer()||!server.usesAuthentication()
                ||!server.enforceSecureProfile()||server.getLevel(level.dimension())!=level
                ||SubLevelContainer.getContainer(level)!=container||container.getLevel()!=level
                ||body.getLevel()!=level||body.isRemoved()||!bodyId.equals(body.getUniqueId())
                ||body.getRuntimeId()!=runtimeId||container.getSubLevel(bodyId)!=body
                ||body.getPlot()!=plot||plot.getSubLevel()!=body
                ||container.physicsSystem()!=system||system.getLevel()!=level||system.getPipeline()!=pipeline
                ||pipelineLevelField.get(pipeline)!=level||activeField.get(pipeline)!=active
                ||sceneField.get(pipeline)!=scene||sceneHandleField.getLong(scene)!=sceneHandle
                ||active.size()>MAX_REGISTERED_BODIES||!active.containsKey(runtimeId)
                ||active.get(runtimeId)!=body){
                retire();return false;
            }
            return true;
        }catch(ReflectiveOperationException|RuntimeException|LinkageError refused){
            retire();return false;
        }
    }
    private boolean postStep(){
        return !SubLevelPhysicsSystem.IN_PHYSICS_STEP
            &&SubLevelPhysicsSystem.currentlySteppingSystem==null
            &&!system.getPaused()&&!server.tickRateManager().isFrozen();
    }
    private record Sample(double x,double y,double z,double qx,double qy,double qz,double qw,
                          double vx,double vy,double vz,double ax,double ay,double az) {
        @Override public String toString(){return "NavigationNativeSample[redacted]";}
        boolean finite(){
            if(!Double.isFinite(x)||!Double.isFinite(y)||!Double.isFinite(z)
                ||!Double.isFinite(qx)||!Double.isFinite(qy)||!Double.isFinite(qz)||!Double.isFinite(qw)
                ||!Double.isFinite(vx)||!Double.isFinite(vy)||!Double.isFinite(vz)
                ||!Double.isFinite(ax)||!Double.isFinite(ay)||!Double.isFinite(az))return false;
            double norm=qx*qx+qy*qy+qz*qz+qw*qw;
            return Double.isFinite(norm)&&Math.abs(norm-1.0)<=0.01;
        }
    }
    /** Exact Rapier overrides, not latest* pose-difference caches or the
     * potentially zero default PhysicsPipeline methods. They fill caller
     * storage using provider scratch cache; no force/control/world edits. */
    private Sample read(long expectedTick){
        if(!live()||!postStep()||level.getGameTime()!=expectedTick)return null;
        var pose=new Pose3d();
        var linear=new Vector3d();
        var angular=new Vector3d();
        if(pipeline.readPose(body,pose)!=pose||!live()||!postStep()||level.getGameTime()!=expectedTick
            ||pipeline.getLinearVelocity(body,linear)!=linear||!live()||!postStep()||level.getGameTime()!=expectedTick
            ||pipeline.getAngularVelocity(body,angular)!=angular||!live()||!postStep()||level.getGameTime()!=expectedTick)
            return null;
        var p=pose.position();var q=pose.orientation();
        var sample=new Sample(p.x,p.y,p.z,q.x,q.y,q.z,q.w,
            linear.x,linear.y,linear.z,angular.x,angular.y,angular.z);
        return sample.finite()?sample:null;
    }
    /** Owner-provided expected revision and post-physics tick, no model
     * integration. One observation per fresh increasing tick; no prior sample
     * is returned on refusal and a lost binding never silently reanchors. */
    Reading sample(UUID expectedSession,long expectedEpoch,long expectedTick){
        if(Thread.currentThread()!=lane||closed)return unavailable(Status.REFUSED);
        if(!ACTIVATION)return unavailable(Status.DISABLED);
        if(sampling)return unavailable(Status.REFUSED);
        if(!session.equals(expectedSession)||epoch!=expectedEpoch){retire();return unavailable(Status.REFUSED);}
        if(expectedTick<0||expectedTick<=lastTick)return unavailable(Status.REFUSED);
        sampling=true;
        try{
            if(!live()||level.getGameTime()!=expectedTick)return unavailable(Status.REFUSED);
            if(!postStep()){retire();return unavailable(Status.UNKNOWN);}
            lastTick=expectedTick;
            var first=read(expectedTick);
            if(first==null){retire();return unavailable(Status.UNKNOWN);}
            var second=read(expectedTick);
            if(!first.equals(second)||!live()||!postStep()||level.getGameTime()!=expectedTick){
                retire();return unavailable(Status.UNKNOWN);
            }
            double horizontal=Math.hypot(first.vx(),first.vz());
            double vertical=first.vy();
            double angular=Math.hypot(Math.hypot(first.ax(),first.ay()),first.az());
            double relativeY=baselineY==null?0.0:first.y()-baselineY;
            if(!Double.isFinite(horizontal)||!Double.isFinite(angular)||!Double.isFinite(relativeY)
                ||horizontal>MAX_NATIVE_SPEED||Math.abs(vertical)>MAX_NATIVE_SPEED
                ||angular>MAX_NATIVE_SPEED||Math.abs(relativeY)>MAX_RELATIVE_Y){
                retire();return unavailable(Status.UNKNOWN);
            }
            if(baselineY==null)baselineY=first.y();
            return new Reading(Status.OBSERVED,Optional.of(new Values(horizontal,vertical,angular,relativeY)));
        }catch(RuntimeException|LinkageError refused){retire();return unavailable(Status.REFUSED);}
        finally{sampling=false;}
    }
    private void retire(){closed=true;baselineY=null;}
    @Override public void close(){if(Thread.currentThread()==lane){retire();}}
}
