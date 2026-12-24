package fr.tlc.playlab;

import java.lang.reflect.Field;
import java.util.concurrent.atomic.AtomicInteger;
import net.minecraft.server.level.ServerLevel;
import dev.simulated_team.simulated.content.blocks.steering_wheel.SteeringWheelBlockEntity;
import dev.ryanhcode.offroad.content.blocks.wheel_mount.WheelMountBlockEntity;

/** Read-only, bounded natural native method observer. Scoped to one exact
 * closed fixture and server thread; no world writes, cancellation, tick
 * invocation, packet or direct steering signal queries. */
public final class NeutralTrace {
    private static volatile NeutralTrace active;
    private static final int CAP=100000;
    private final ServerLevel level;
    private final SteeringWheelBlockEntity wheel;
    private final WheelMountBlockEntity left,right;
    private final Field inUse;
    private long started;
    private int tickHead,tickReturn,updateHead,updateReturn,zeroUpdate,frontLeft,frontRight,minUse,maxUse,lastLeft,lastRight;
    private float lastRequested,lastInternal;
    private volatile boolean fault;
    private final AtomicInteger offLeft=new AtomicInteger(),offRight=new AtomicInteger();
    record Snapshot(long elapsed,int tickHead,int tickReturn,int updateHead,int updateReturn,int zeroUpdate,
                    int frontLeft,int frontRight,int offLeft,int offRight,int minUse,int maxUse,int nowUse,int lastLeft,int lastRight,
                    float lastRequested,float lastInternal){}
    NeutralTrace(ServerLevel l,SteeringWheelBlockEntity w,WheelMountBlockEntity a,WheelMountBlockEntity b)throws ReflectiveOperationException{
        level=l;wheel=w;left=a;right=b;
        inUse=SteeringWheelBlockEntity.class.getDeclaredField("inUse");
        if(inUse.getType()!=int.class||!inUse.trySetAccessible()||a==b||active!=null||!scope())throw new IllegalStateException("trace scope");
        active=this;
    }
    boolean scope(){
        return level.getServer().isSameThread()&&level.players().isEmpty()&&level.getServer().getPlayerList().getPlayers().isEmpty();
    }
    void begin(){
        if(active!=this||!scope()||fault)throw new IllegalStateException("trace scope");
        started=level.getGameTime();
        tickHead=tickReturn=updateHead=updateReturn=zeroUpdate=frontLeft=frontRight=0;
        offLeft.set(0);offRight.set(0);minUse=Integer.MAX_VALUE;maxUse=0;lastLeft=lastRight=0;lastRequested=0;lastInternal=0;
    }
    void close(){if(active==this)active=null;}
    private int inc(int old){if(old>=CAP){fault=true;return old;}return old+1;}
    private int use(){
        try{
            int n=inUse.getInt(wheel);
            if(n<0||n>CAP){fault=true;return -1;}
            return n;
        }catch(ReflectiveOperationException|RuntimeException ex){fault=true;return -1;}
    }
    private void state(){
        int n=use();if(n>=0){minUse=Math.min(minUse,n);maxUse=Math.max(maxUse,n);}
        if(!Float.isFinite(wheel.targetAngleToUpdate)||!Float.isFinite(wheel.targetAngle)||!Float.isFinite(wheel.getAngle()))fault=true;
    }
    Snapshot snapshot(){
        if(active!=this||!scope()||fault)throw new IllegalStateException("trace refused");
        int now=use();if(fault)throw new IllegalStateException("trace value");
        long elapsed=level.getGameTime()-started;if(elapsed<0||elapsed>CAP)throw new IllegalStateException("trace clock");
        return new Snapshot(elapsed,tickHead,tickReturn,updateHead,updateReturn,zeroUpdate,frontLeft,frontRight,offLeft.get(),offRight.get(),
                minUse==Integer.MAX_VALUE?-1:minUse,maxUse,now,lastLeft,lastRight,lastRequested,lastInternal);
    }
    public static void wheelHead(Object o){
        NeutralTrace t=active;if(t==null||o!=t.wheel)return;
        if(!t.scope()){t.fault=true;return;}
        t.tickHead=t.inc(t.tickHead);t.state();
    }
    public static void wheelReturn(Object o){
        NeutralTrace t=active;if(t==null||o!=t.wheel)return;
        if(!t.scope()){t.fault=true;return;}
        t.tickReturn=t.inc(t.tickReturn);t.state();
    }
    public static void updateHead(Object o,float requested){
        NeutralTrace t=active;if(t==null||o!=t.wheel)return;
        if(!t.scope()||!Float.isFinite(requested)){t.fault=true;return;}
        t.updateHead=t.inc(t.updateHead);if(requested==0f)t.zeroUpdate=t.inc(t.zeroUpdate);
        t.lastRequested=requested;t.state();
    }
    public static void updateReturn(Object o,float requested){
        NeutralTrace t=active;if(t==null||o!=t.wheel)return;
        if(!t.scope()||!Float.isFinite(requested)){t.fault=true;return;}
        t.updateReturn=t.inc(t.updateReturn);t.lastInternal=t.wheel.targetAngle;t.state();
    }
    public static void frontReturn(Object o,Integer value){
        NeutralTrace t=active;if(t==null||(o!=t.left&&o!=t.right))return;
        if(value==null||value< -15||value>15){t.fault=true;return;}
        // Physics callback may run outside server thread. Never query world or
        // cache there; count exact natural off-thread returns separately only.
        if(!t.level.getServer().isSameThread()){
            var count=o==t.left?t.offLeft:t.offRight;
            int n=count.updateAndGet(v->v<CAP?v+1:CAP);
            if(n>=CAP)t.fault=true;
            return;
        }
        if(!t.scope()){t.fault=true;return;}
        if(o==t.left){t.frontLeft=t.inc(t.frontLeft);t.lastLeft=value;}
        else{t.frontRight=t.inc(t.frontRight);t.lastRight=value;}
    }
}
