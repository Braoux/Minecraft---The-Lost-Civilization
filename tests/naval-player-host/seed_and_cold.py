#!/usr/bin/env python3
"""Ordinary naval seed + independent cold clone, exactly one approved hosted run.
No artifact upload, no player, no campaign. Output is a private staging checkpoint."""
import hashlib,importlib.util,json,math,os,re,resource,secrets,shutil,signal,subprocess,sys,time,uuid
from pathlib import Path
import compile_only as c
import naval_world_gate as gate
import naval_export_candidate as exp
import naval_sable_canonical as canonical
r=c.r
WORLD="tlc-naval294-station"
ABI=c.B.parent/'gametest-harness/check_naval294_348_abi.py'
ABI_HASH='974e93ee6b12eb99cc782b92e214c2654cbc8701d40dc8dc16211d76ef74043f'
DEEP='create_submarine-3.4.8.jar'
DEEP_URL='https://cdn.modrinth.com/data/mva5q4qZ/versions/ZL3n46XL/'+DEEP
MAX_LOG=8<<20
UID=r'([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})'
PREFIX='TLC_NAVAL294_'
NS='''set -euo pipefail
ip link set lo up
test "$(ip -o link show | wc -l)" -eq 1
test "$(ip -o link show | awk -F': ' '{print $2}')" = lo
test -z "$(ip -o -4 route show default)"
test -z "$(ip -o -6 route show default)"
cd "$5"
echo TLC_NAVAL294_HOST_NAMESPACE_LOOPBACK_ONLY
exec setpriv --reuid "$1" --regid "$2" --clear-groups --no-new-privs \
  --inh-caps=-all --ambient-caps=-all --bounding-set=-all \
  env -i HOME="$3" JAVA_HOME="$4" PATH="$4/bin:/usr/bin:/bin" LANG=C.UTF-8 \
  "$4/bin/java" -Xms1G -Xmx3G -Dtlc.playerlab.naval294.armed=true \
  -Dtlc.playerlab.naval294.mode="$7" -Dtlc.playerlab.naval294.nonce="$6" -Dtlc.playerlab.naval294.root="$5" \
  @libraries/net/neoforged/neoforge/21.1.268/unix_args.txt nogui
'''
def abi_module():
    r.need(r.sha(ABI)==ABI_HASH)
    spec=importlib.util.spec_from_file_location('naval348_exact_abi',ABI);a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
    a.CHECKS['com.maxenonyme.highseas.block.entity.BoatEngineBlockEntity']+=(
      r"public boolean isEnabled\(\);",r"public void toggleEnabled\(\);",
      r"public int getThrottleCap\(\);",r"public void setThrottleCap\(int\);",
      r"public static net\.minecraft\.world\.phys\.Vec3 helmAnchor\(net\.minecraft\.core\.BlockPos, net\.minecraft\.core\.Direction\);",
    )
    a.CHECKS['dev.ryanhcode.sable.companion.math.Pose3dc']=(r"public default net\.minecraft\.world\.phys\.Vec3 transformPosition\(net\.minecraft\.world\.phys\.Vec3\);",)
    return a
def props():
    return {'level-name':WORLD,'level-seed':'2942026','level-type':'minecraft:flat','generate-structures':'false',
      'generator-settings':json.dumps({'biome':'minecraft:plains','layers':[{'block':'minecraft:bedrock','height':1},{'block':'minecraft:dirt','height':1},{'block':'minecraft:grass_block','height':1}],'structure_overrides':[]},separators=(',',':')),
      'server-ip':'127.0.0.1','server-port':'0','online-mode':'true','white-list':'true','enforce-whitelist':'true','enable-rcon':'false','enable-query':'false','enable-status':'false',
      'enable-jmx-monitoring':'false','difficulty':'peaceful','spawn-monsters':'false','spawn-animals':'false','spawn-npcs':'false','view-distance':'4','simulation-distance':'4','max-players':'1',
      'gamemode':'creative','force-gamemode':'true','spawn-protection':'0'}
def mkdir_root(parent,nonce,d,mods,host,a):
    root=parent/(WORLD+'-'+nonce);root.mkdir(mode=0o700)
    shutil.copytree(d/'libraries',root/'libraries')
    (root/'mods').mkdir();(root/'home').mkdir()
    for name in a.PIN:
        a.pinned(mods/name,name)
        shutil.copyfile(mods/name,root/'mods'/name);a.pinned(root/'mods'/name,name)
    shutil.copyfile(host,root/'mods'/host.name);r.need(r.sha(root/'mods'/host.name)==r.sha(host))
    r.need({p.name for p in (root/'mods').iterdir()}==set(a.PIN)|{host.name})
    for n,raw in {'server.properties':''.join(f'{k}={v}\n' for k,v in props().items()),'ops.json':'[]\n','whitelist.json':'[]\n','eula.txt':'eula=true\n'}.items():r.exclusive(root/n,raw.encode())
    r.need(not (root/WORLD).exists())
    return root
def group_exists(pid):
    try:os.killpg(pid,0);return True
    except ProcessLookupError:return False
    except PermissionError:return True
def stop_group(proc):
    for sig,wait in ((signal.SIGTERM,5),(signal.SIGKILL,3)):
        if not group_exists(proc.pid):break
        try:os.killpg(proc.pid,sig)
        except ProcessLookupError:break
        try:proc.wait(timeout=wait)
        except subprocess.TimeoutExpired:pass
    try:proc.wait(timeout=2)
    except subprocess.TimeoutExpired:raise RuntimeError('group cleanup failed')
    until=time.monotonic()+3
    while group_exists(proc.pid) and time.monotonic()<until:time.sleep(.05)
    r.need(not group_exists(proc.pid))
def parse(raw,rc,mode):
    r.need(rc==0 and len(raw)<=MAX_LOG and b'joined the game' not in raw.lower() and b'logged in with entity id' not in raw.lower())
    lines=raw.splitlines();isolation=(PREFIX+'HOST_NAMESPACE_LOOPBACK_ONLY').encode()
    r.need(lines.count(isolation)==1)
    candidates=[i for i,l in enumerate(lines) if PREFIX.encode() in l and isolation not in l]
    r.need(candidates and lines.index(isolation)<min(candidates))
    marks=[l[l.index(PREFIX.encode()):].decode('ascii','strict') for l in lines if PREFIX.encode() in l and isolation not in l]
    arm=PREFIX+'HOST_ARMED mode='+mode+' tickets=16'
    if mode=='SEED':
        fixed=[arm,PREFIX+'HOST_INSTALL guard=18060 solids=2319 waters=6003 hull=58',
          PREFIX+'HOST_ASSEMBLY hull=58 seats=3 engine=1 source_empty=58',PREFIX+'HOST_STOCK coal=8 cap=2 disabled=1']
        pat=PREFIX+'SEED_PASS uuid='+UID+' hull=58 seats=3 signs=3 coal=8 cap=2 disabled=1 idle=20 players=0'
    else:
        r.need(mode=='COLD');fixed=[arm];pat=PREFIX+'COLD_PASS uuid='+UID+' idle=20 players=0'
    r.need(len(marks)==len(fixed)+1 and marks[:-1]==fixed)
    m=re.fullmatch(pat,marks[-1]);r.need(m is not None)
    ident=m[1];r.need(uuid.UUID(ident).int!=0 and str(uuid.UUID(ident))==ident)
    stops=[i for i,l in enumerate(lines) if b"Stopping server" in l]
    r.need(len(stops)==1 and stops[0]>max(candidates))
    saves=[i for i,l in enumerate(lines) if b"All dimensions are saved" in l and i>stops[0]]
    r.need(len(saves)==1)
    return ident
def run(root,nonce,java,mode):
    cmd=['timeout','--kill-after=10s','180s','sudo','-n','unshare','--net','--pid','--fork','--kill-child','--mount-proc',
      '/bin/bash','-c',NS,'isolated-naval',str(os.getuid()),str(os.getgid()),str(root/'home'),str(java),str(root),nonce,mode]
    log=root/'naval-private.log';began=time.monotonic();abort=False
    def limit():resource.setrlimit(resource.RLIMIT_FSIZE,(64<<20,64<<20));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    with log.open('xb') as out:
        proc=subprocess.Popen(cmd,stdout=out,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,close_fds=True,start_new_session=True,preexec_fn=limit)
        try:
            while proc.poll() is None:
                if log.stat().st_size>MAX_LOG or time.monotonic()-began>195:abort=True;break
                if (root/WORLD).exists():r.files(root/WORLD)
                time.sleep(.5)
        finally:
            if proc.poll() is None or group_exists(proc.pid):
                abort=True;stop_group(proc)
        r.need(not abort)
    with log.open('rb') as f:raw=f.read(MAX_LOG+1)
    try:return parse(raw,proc.returncode,mode)
    except Exception:
        # Fixed category only; never export raw logs or a partially accepted marker.
        print("TLC_NAVAL294_ORDINARY_STAGE_REFUSED mode="+mode,flush=True);raise
def world_index(root,expect_lock=True):return gate.snapshot(root/WORLD,expect_lock)
def proof_data(root,nonce,ident):
    f=root/'.naval-seed-proof';r.need(f.is_file() and not f.is_symlink() and f.stat().st_size<=256)
    body=f.read_text(encoding="ascii").splitlines()
    r.need(len(body)==4 and body[:3]==['TLC_NAVAL294_SEED_PROOF_V1',nonce,ident])
    r.need(re.fullmatch(r'-?[0-9]{1,3}\.\d{5},-?[0-9]{1,3}\.\d{5},-?[0-9]{1,3}\.\d{5}',body[3]) is not None)
    x,y,z=map(float,body[3].split(','));r.need(all(map(math.isfinite,(x,y,z))) and abs(x)<=128 and abs(z)<=128 and -54<=y<=-51.5)
    return f.read_bytes()
def main(lab):
    r.need(os.environ.get('TLC_NAVAL294_SEED_ARMED')=='yes' and os.environ.get('GITHUB_ACTIONS')=='true'
      and os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted' and os.environ.get('GITHUB_REPOSITORY')=='Braoux/Minecraft---The-Lost-Civilization'
      and os.environ.get('GITHUB_ACTOR')=='Braoux' and os.environ.get('GITHUB_TRIGGERING_ACTOR')=='Braoux' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1' and os.getuid()!=0)
    os.umask(0o077)
    temp=Path(os.environ['RUNNER_TEMP']).resolve()
    r.need(lab.is_absolute() and lab.resolve()==lab and lab.parent==temp and lab.name.startswith('tlc-naval294-seed.') and lab.is_dir() and not list(lab.iterdir()))
    java=Path(os.environ['JAVA_HOME_21_X64']).resolve();r.need((java/'bin/javac').is_file())
    (lab/'home').mkdir();d,mods=r.prefetch(lab,java);a=abi_module()
    raw=r.fetch(DEEP_URL,'cdn.modrinth.com',a.PIN[DEEP][0]);r.exclusive(mods/DEEP,raw)
    for name in a.PIN:a.pinned(mods/name,name)
    r.need({p.name for p in mods.iterdir()}==set(a.PIN));a.abi(mods,java)
    host=c.build(lab,java,d);host_hash=r.sha(host);lib=r.index(d/'libraries',900<<20)
    # No network fetches from this point. Only closed namespaces can start.
    nonce=secrets.token_hex(16);source=mkdir_root(lab,nonce,d,mods,host,a)
    r.need(r.index(source/'libraries',900<<20)==lib)
    r.exclusive(source/'.naval-seed-arm',f'TLC_NAVAL294_SEED_V1\n{nonce}\n'.encode())
    ident=run(source,nonce,java,'SEED')
    r.need((source/'.naval-seed-attempt').read_bytes()==b'ONE EXACT NAVAL294 INSTALL ATTEMPT\n' and not (source/'.naval-host-disabled').exists())
    proof=proof_data(source,nonce,ident);world=world_index(source)
    for name in a.PIN:a.pinned(source/'mods'/name,name)
    r.need(r.sha(source/'mods'/host.name)==host_hash and r.index(source/'libraries',900<<20)==lib)
    parent=lab/'cold';parent.mkdir();cold=mkdir_root(parent,nonce,d,mods,host,a)
    gate.clone_without_lock(source/WORLD,cold/WORLD,world)
    r.need(world_index(cold,False)==gate.without_lock(world))
    r.exclusive(cold/'.naval-seed-attempt',b'ONE EXACT NAVAL294 INSTALL ATTEMPT\n')
    r.exclusive(cold/'.naval-seed-proof',proof);r.exclusive(cold/'.naval-cold-seal',f'TLC_NAVAL294_COLD_V1\n{nonce}\n{ident}\n'.encode())
    r.need(run(cold,nonce,java,'COLD')==ident)
    r.need((cold/'.naval-cold-complete').read_bytes()==f'TLC_NAVAL294_COLD_PASS\n{nonce}\n{ident}\n'.encode() and not (cold/'.naval-host-disabled').exists())
    for name in a.PIN:a.pinned(cold/'mods'/name,name)
    r.need(r.sha(cold/'mods'/host.name)==host_hash and r.index(cold/'libraries',900<<20)==lib)
    r.need(world_index(source)==world and proof_data(source,nonce,ident)==proof and (source/'.naval-seed-attempt').read_bytes()==b'ONE EXACT NAVAL294 INSTALL ATTEMPT\n')
    cold_world=world_index(cold)
    for root in (source,cold):
        r.need({p.name for p in (root/'mods').iterdir()}==set(a.PIN)|{host.name})
    # Known private-only generated config or stale Sable storage bytes are
    # carried into the isolated cold clone, but not eligible for export.
    export_index=None
    try:export_index=gate.export_index(world)
    except gate.Refused as exc:
        r.need(str(exc)=='WORLD_EXPORT_HELD')
    manifest={'schema':2,'kind':'private synthetic staging checkpoint, NOT release','nonce':nonce,'uuid':ident,'source_root_name':source.name,'host_jar_sha256':host_hash,'world_snapshot':world,'cold_world_snapshot':cold_world,'export_candidate_files':export_index,'player_release':False}
    r.exclusive(lab/'naval-seed-ready.json',(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode())
    print("TLC_NAVAL294_ORDINARY_SEED_AND_COLD_PASS players=0 source_unchanged=1 release=0")
    print("TLC_NAVAL294_EXPORT_SCOPE "+("SCOPED_NOT_RELEASED" if export_index is not None else "HOLD"))
    for hold in world["export_hold"]:
        r.need(hold in ("WORLD_CONFIG_PRIVATE_ONLY","WORLD_SABLE_STALE_PRIVATE_ONLY"))
        print("TLC_NAVAL294_EXPORT_HOLD reason="+hold,flush=True)
    for name in sorted(set(world["files"])&gate.PRIVATE_TOML):
        meta=world["files"][name];kind="submarine" if name=="serverconfig/create_submarine-server.toml" else "high_seas"
        print(f"TLC_NAVAL294_CONFIG_DEFAULT kind={kind} bytes={meta['bytes']} sha256={meta['sha256']}",flush=True)
    if os.environ.get("TLC_NAVAL294_EXPORT_CANDIDATE")=="yes":
        candidate_world=source/WORLD;candidate_snapshot=world;normalization={}
        if "WORLD_SABLE_STALE_PRIVATE_ONLY" in world["export_hold"]:
            parent=lab/'canonical-source';parent.mkdir()
            candidate_world=parent/WORLD
            candidate_snapshot,normalization=canonical.prepare(source/WORLD,candidate_world,world)
            r.need("WORLD_SABLE_STALE_PRIVATE_ONLY" not in candidate_snapshot["export_hold"])
        omitted=exp.omit_defaults(candidate_snapshot);recreated={}
        if omitted or normalization:
            # Distinct execution clone only. A canonical donor is never started.
            parent=lab/'candidate-cold';parent.mkdir();derived=mkdir_root(parent,nonce,d,mods,host,a)
            if normalization:
                r.need(canonical.verify(source/WORLD,candidate_world,world)==(candidate_snapshot,normalization))
                shutil.copytree(candidate_world,derived/WORLD)
                r.need(world_index(derived,False)==candidate_snapshot)
            else:gate.clone_without_lock(source/WORLD,derived/WORLD,world)
            for name,meta in omitted.items():
                target=derived/WORLD/name
                raw=gate.secure_read(target,65536);r.need(exp.metadata(raw)==meta)
                target.unlink()
            r.need(world_index(derived,False)==exp.omit_index(candidate_snapshot,omitted))
            r.exclusive(derived/'.naval-seed-attempt',b'ONE EXACT NAVAL294 INSTALL ATTEMPT\n')
            r.exclusive(derived/'.naval-seed-proof',proof);r.exclusive(derived/'.naval-cold-seal',f'TLC_NAVAL294_COLD_V1\n{nonce}\n{ident}\n'.encode())
            r.need(run(derived,nonce,java,'COLD')==ident)
            r.need((derived/'.naval-cold-complete').read_bytes()==f'TLC_NAVAL294_COLD_PASS\n{nonce}\n{ident}\n'.encode() and not (derived/'.naval-host-disabled').exists())
            for name in a.PIN:a.pinned(derived/'mods'/name,name)
            r.need({p.name for p in (derived/'mods').iterdir()}==set(a.PIN)|{host.name}
                and r.sha(derived/'mods'/host.name)==host_hash and r.index(derived/'libraries',900<<20)==lib)
            observed=world_index(derived)
            recreated={n:observed["files"][n] for n in sorted(set(observed["files"])&gate.PRIVATE_TOML)}
            if recreated!=omitted:
                print("TLC_NAVAL294_CANDIDATE_HELD reason=EXPORT_DEFAULT_RECREATION_MISMATCH",flush=True);return
            if omitted:print(f"TLC_NAVAL294_DEFAULT_REGEN_PASS configs={len(recreated)} same_bytes=1 same_uuid=1 players=0",flush=True)
            if normalization:
                r.need(canonical.verify(source/WORLD,candidate_world,world)==(candidate_snapshot,normalization))
                print(f"TLC_NAVAL294_CANONICAL_SABLE_PASS pages={len(normalization)} changed_bytes={sum(x['zeroed_nonzero_bytes'] for x in normalization.values())} active_records={sum(x['records'] for x in normalization.values())} same_uuid=1 players=0",flush=True)
        r.need(world_index(source)==world and world_index(cold)==cold_world and proof_data(source,nonce,ident)==proof)
        source_pins={k:r.sha(v) for k,v in {"java":c.SRC,"metadata":c.META,"fixture":c.FIXTURE,"runner":Path(__file__).resolve(),"gate":Path(gate.__file__).resolve(),"export":Path(exp.__file__).resolve(),"canonical":Path(canonical.__file__).resolve()}.items()}
        artifact_pins={n:{"bytes":a.PIN[n][0],"sha1":a.PIN[n][1],"sha512":a.PIN[n][2],"sha256":a.PIN[n][3]} for n in sorted(a.PIN)}
        original_hash=gate.sha(exp.manifest_bytes(world))
        archive,digest,public=exp.build_archive(lab,candidate_world,host,proof,candidate_snapshot,omitted,recreated,nonce,ident,source_pins,artifact_pins,normalization,original_hash)
        r.need(world_index(source)==world and world_index(cold)==cold_world)
        if normalization:r.need(canonical.verify(source/WORLD,candidate_world,world)==(candidate_snapshot,normalization))
        receipt={"schema":1,"kind":"checked synthetic candidate, not playable","archive_sha256":digest,"archive_bytes":archive.stat().st_size,"world_files":len(public["world_files"]),"defaults_recreated":len(recreated),"canonical_pages":len(normalization),"canonical_changed_bytes":sum(x["zeroed_nonzero_bytes"] for x in normalization.values()),"players":0,"same_uuid":True,"source_unchanged":True,"player_release":False,"native_driving":False}
        r.exclusive(lab/'naval294-aggregate-receipt.json',(json.dumps(receipt,sort_keys=True)+"\n").encode())
        print("TLC_NAVAL294_CANDIDATE_CHECKED archive=1 players=0 release=0",flush=True)
if __name__=='__main__':
    try:
        r.need(len(sys.argv)==2);main(Path(sys.argv[1]))
    except gate.Refused as exc:
        print("TLC_NAVAL294_WORLD_REFUSED reason="+str(exc),file=sys.stderr)
        details=getattr(exc,"mca_length",None)
        if details is not None:
            kind,size,digest,name_hash=details
            print(f"TLC_NAVAL294_MCA_LENGTH kind={kind} bytes={size} sha256={digest} name_sha256={name_hash}",file=sys.stderr)
        raise SystemExit(2)
    except Exception:
        print("TLC_NAVAL294_ORDINARY_SEED_NOT_PROVEN",file=sys.stderr);raise SystemExit(2)
