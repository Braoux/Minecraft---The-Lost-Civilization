"""Pure, locked source selection for a future, independently receipted 64RPM common lab.
No writes, archive selection, runtime, old source substitutions or activation."""
from hashlib import sha256
from pathlib import Path

BASE_PLAN='tests/ground-player-mode/src/main/java/GroundPlan.java'
F_PLAN='tests/ground-speed-64-native/src/main/java/GroundPlan.java'
WITNESS='tests/ground-player-mode/src/main/java/GroundWitness.java'
POLICY='lab/playable/unified/native/player/vehicles/VehicleInteractionPolicy.java'
STOCK='lab/playable/unified/native/GroundStockStation.java'
PINS={
 BASE_PLAN:'16fb27c46c427097afcc6699c4734b6a43f966d326ac849b6e385b629e2092f5',
 F_PLAN:'8145a46416e81d293873122e53d8f2baf439619e35a76ecc57bd78bf0f5e9059',
 WITNESS:'45d33a85fa752548a154715618ad9c46f0027fe6f94a6e307cd87b5079f2ae01',
 POLICY:'5fccea30fb7a684004c5facc68e08775dc77f1be3daa67591f408b9debaed19e',
 STOCK:'e80ce663385ae8549c3a199ef63dcc54b4bcd02bb1e6fd60ccc65be2d3619325',
}
GROUND64_EXPORT=None
GROUND64_REVIEWED=False
NATIVE_F_RUN='51602322292'
NATIVE_F_JOB='159493866624'

def need(ok):
    if not ok: raise ValueError('exact ground64 source refused')

def exact(root,rel):
    path=root/rel
    need(root.is_absolute() and root.resolve()==root and path.resolve()==path and path.is_file() and not path.is_symlink())
    raw=path.read_bytes();need(sha256(raw).hexdigest()==PINS[rel])
    return raw

def once(raw,old,new):
    need(raw.count(old)==1)
    return raw.replace(old,new,1)

def relocated(raw):
    return once(raw,b'package fr.tlc.playlab;',b'package fr.tlc.unified;')

def locked_sources(root):
    # Both plans must remain exact. The canonical 32RPM source never changes.
    a=exact(root,BASE_PLAN);b=exact(root,F_PLAN);w=exact(root,WITNESS)
    need(a!=b); exact(root,STOCK)
    return {'GroundPlan.java':relocated(b),'GroundWitness.java':relocated(w)}

def locked_policy(root):
    p=exact(root,POLICY)
    p=once(p,b'ENGINE=new BlockPos(0,0,1)',b'ENGINE=new BlockPos(0,1,1)')
    p=once(p,b'import com.simibubi.create.content.contraptions.actors.seat.SeatBlock;',b'import com.simibubi.create.content.contraptions.actors.seat.SeatBlock;\nimport com.simibubi.create.content.kinetics.base.KineticBlockEntity;\nimport com.simibubi.create.content.kinetics.base.IRotate;')
    old=b'''        if(!state(at,"simulated:white_portable_engine[facing=east]")||!(level.getBlockEntity(at) instanceof PortableEngineBlockEntity e)
            ||e.isCurrentFuelInfinite()||e.isSuperHeated())return null;
        return e;'''
    new=b'''        var actual=level.getBlockState(at);
        if(!actual.hasProperty(BlockStateProperties.LIT))return null;
        boolean lit=actual.getValue(BlockStateProperties.LIT);
        if(!state(at,"simulated:white_portable_engine[facing=east,lit="+lit+"]")||!(level.getBlockEntity(at) instanceof PortableEngineBlockEntity e)
            ||e.isCurrentFuelInfinite()||e.isSuperHeated()||lit!=(e.getCurrentBurnTime()>0))return null;
        return e;'''
    p=once(p,old,new)
    # Native gearing must be ready before releasing brake; no extra permitted action.
    p=once(p,b'''    private boolean oneCoalEngine(ServerSubLevel rig){''',b'''    private boolean native64Ready(ServerSubLevel rig,PortableEngineBlockEntity e){
        BlockPos input=mapped(rig,new BlockPos(1,1,1)),axle=mapped(rig,new BlockPos(1,0,2));
        if(!state(input,"create:large_cogwheel[axis=x]")||!state(axle,"create:cogwheel[axis=x]")
            ||!(level.getBlockEntity(input) instanceof KineticBlockEntity i)
            ||!(level.getBlockEntity(axle) instanceof KineticBlockEntity a))return false;
        float speed=e.getGeneratedSpeed();
        if(!IRotate.StressImpact.isEnabled()||Math.abs(speed)!=32f||e.getSpeed()!=speed||i.getSpeed()!=speed||a.getSpeed()!=-2f*speed
            ||e.isOverStressed()||i.isOverStressed()||a.isOverStressed())return false;
        for(int x:new int[]{0,2})for(int z:new int[]{-2,2}){
            BlockPos pos=mapped(rig,new BlockPos(x,0,z));
            if(!state(pos,"offroad:wheel_mount[facing="+(x==0?"west":"east")+"]")
                ||!(level.getBlockEntity(pos) instanceof KineticBlockEntity k)||k.isOverStressed()
                ||k.getSpeed()!=(z==2?a.getSpeed():0f))return false;
        }
        return true;
    }
    private boolean oneCoalEngine(ServerSubLevel rig){''')
    return once(p,b'''return (fuel.isEmpty()||stockCoal(fuel,1))&&(e.getCurrentBurnTime()>0||stockCoal(fuel,1));''',b'''return (fuel.isEmpty()||stockCoal(fuel,1))&&e.getCurrentBurnTime()>0&&native64Ready(rig,e);''')

def active_sources(*_args,**_kwargs):
    # Deliberately impossible, even environment/config input cannot select.
    raise ValueError('ground64 independent common seed/cold/export/owner hold')

RUNNER='lab/playable/unified/native/run_closed.py'
RUNNER_PIN='3ff089304ed8ab0bef0287440172e8e4d23d6aff94dd9bd5235b683d1fc13382'
RUNNER_CANDIDATE='lab/playable/unified/native/run_ground64_closed.py'
BRANCH='refs/heads/ci/546-unified-ground64-seed-once-20261224'
WORKFLOW='.github/workflows/unified546-ground64-seed-once.yml'

def locked_runner_source(root):
    """Materialization proposal for a separate immutable branch; not executed.
    All original native seed/cold checks stay. All historic exports refused.
    A future reviewed sole-workflow child must explicitly select this branch."""
    locked_sources(root)
    path=root/RUNNER
    need(path.resolve()==path and path.is_file() and not path.is_symlink())
    raw=path.read_bytes();need(sha256(raw).hexdigest()==RUNNER_PIN)
    raw=once(raw,b"UNION_BRANCH='refs/heads/ci/546-unified-habitable-train-seed-once-20261224'",("UNION_BRANCH='"+BRANCH+"'").encode())
    raw=once(raw,b"UNION_WORKFLOW='.github/workflows/unified546-habitable-train-seed-once.yml'",("UNION_WORKFLOW='"+WORKFLOW+"'").encode())
    raw=once(raw,b"export=e.get('TLC_UNIFIED_JOINT_EXPORT','');need(export in ('','yes'))",b"export=e.get('TLC_UNIFIED_JOINT_EXPORT','');need(export=='' and e.get('TLC_UNIFIED_GROUND64','')=='yes')")
    raw=once(raw,b"branch,workflow=(JOINT_EXPORT_BRANCH,JOINT_EXPORT_WORKFLOW) if export=='yes' else (UNION_BRANCH,UNION_WORKFLOW)",b"branch,workflow=UNION_BRANCH,UNION_WORKFLOW")
    raw=once(raw,b"if export=='yes':_EXPORT_AUTHORITY=(object(),lab,head,pin)",b"need(_EXPORT_AUTHORITY is None)")
    start=raw.index(b'def export_authorized(authority,lab):\n')
    end=raw.index(b'def activate_export_helper(raw):\n',start)
    raw=raw[:start]+b'def export_authorized(authority,lab):\n    return False # independent 64 seed/cold; no historic export\n'+raw[end:]
    raw=once(raw,PINS[BASE_PLAN].encode(),PINS[F_PLAN].encode())
    raw=once(raw,b"src=ROOT/'tests/ground-player-mode/src/main/java'/name",b"src=ROOT/('tests/ground-speed-64-native/src/main/java' if name=='GroundPlan.java' else 'tests/ground-player-mode/src/main/java')/name")
    raw=once(raw,b"target=lab/'ground-source';target.mkdir()",b"need(digest(ROOT/'tests/ground-player-mode/src/main/java/GroundPlan.java')=='"+PINS[BASE_PLAN].encode()+b"')\n    target=lab/'ground-source';target.mkdir()")
    raw=once(raw,b"    if _EXPORT_AUTHORITY is not None:\n        # Exact distinct joint authority, not historical ten or eleven branch.",b"    need(_EXPORT_AUTHORITY is None)\n    if _EXPORT_AUTHORITY is not None:\n        # Unreachable historic export code retained byte-exact for review.")
    raw=once(raw,b'    print(f\'TLC_UNIFIED_CORE_COMPLETE stations=11',b'    print("TLC_UNIFIED_GROUND64_SEED_COLD_COMPLETE variant=64rpm old_schema4_export=0 release=0",flush=True)\n    print(f\'TLC_UNIFIED_CORE_COMPLETE stations=11')
    return raw
