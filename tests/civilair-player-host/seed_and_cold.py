#!/usr/bin/env python3
"""Exactly one approved hosted civilian stock-air seed + cold clone; synthetic archive only."""
import hashlib,importlib.util,json,os,re,resource,secrets,shutil,signal,subprocess,sys,time,zipfile
from pathlib import Path
import compile_only as c
import civilair_seed_gate as a
r=c.r
WORLD=a.WORLD
BRANCH="refs/heads/ci/civilair-seed-cold-once-20261223"
WORKFLOW=".github/workflows/civilair-seed-cold-once.yml"
GATE=c.B.parent/'rail-release-staging/rail_release_gate.py'
GATE_SHA="5b619e9e9bf59199952fea2ad56b0afac42c06dc33f9ae0ac69589c55afd43f7"
NAME="immersive_aircraft-neoforge-1.7.0+1.21.1.jar"
URL="https://cdn.modrinth.com/data/x3HZvrj6/versions/xO17G766/immersive_aircraft-neoforge-1.7.0%2B1.21.1.jar"
PIN=(2543237,"5cf33cd634a88ec5728668bf13421645f11fbbe4","a5dbd47dc22aaaeb7bc0151af98ae8b1c53b41e6fb14ada56586dc721142e51f95a681dff146f2f93df011e63ef74e6cc475be20124713ff2c4134cd2ce66294","27c8e60eb1b86eeb12ab916af0d057a08cb64df5cc4a38616a370b42c00a311d")
NS='''set -euo pipefail
ip link set lo up
test "$(ip -o link show | wc -l)" -eq 1
test "$(ip -o link show | awk -F': ' '{print $2}')" = lo
test -z "$(ip -o -4 route show default)"
test -z "$(ip -o -6 route show default)"
cd "$5"
echo TLC_CIVILAIR_HOST_NAMESPACE_LOOPBACK_ONLY
ulimit -f 65536
ulimit -c 0
exec setpriv --reuid "$1" --regid "$2" --clear-groups --no-new-privs \
  --inh-caps=-all --ambient-caps=-all --bounding-set=-all \
  env -i HOME="$3" JAVA_HOME="$4" PATH="$4/bin:/usr/bin:/bin" LANG=C.UTF-8 \
  "$4/bin/java" -Xms1G -Xmx3G -Dtlc.playerlab.civilair.armed=true \
  -Dtlc.playerlab.civilair.mode="$7" -Dtlc.playerlab.civilair.nonce="$6" -Dtlc.playerlab.civilair.root="$5" \
  @libraries/net/neoforged/neoforge/21.1.268/unix_args.txt nogui
'''
def rail_gate():
    r.need(r.sha(GATE)==GATE_SHA)
    spec=importlib.util.spec_from_file_location('civilair_exact_closed_world_helpers',GATE)
    g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g);return g
def pinned(path):
    r.need(path.name==NAME and path.is_file() and not path.is_symlink() and path.stat().st_size==PIN[0])
    raw=path.read_bytes();r.need(len(raw)==PIN[0] and tuple(hashlib.new(h,raw).hexdigest() for h in ('sha1','sha512','sha256'))==PIN[1:]);return raw
def abi(path,java,lab):
    raw=pinned(path)
    checks={
      "immersive_aircraft.entity.BiplaneEntity":(r"public immersive_aircraft\.entity\.BiplaneEntity\(net\.minecraft\.world\.entity\.EntityType<.*>, net\.minecraft\.world\.level\.Level\);",),
      "immersive_aircraft.entity.AirshipEntity":(r"public immersive_aircraft\.entity\.AirshipEntity\(net\.minecraft\.world\.entity\.EntityType<.*>, net\.minecraft\.world\.level\.Level\);",),
      "immersive_aircraft.entity.VehicleEntity":(r"public int getPassengerSpace\(\);",),
      "immersive_aircraft.entity.InventoryVehicleEntity":(
        r"public immersive_aircraft\.entity\.inventory\.VehicleInventoryDescription getInventoryDescription\(\);",
        r"public .* getInventory\(\);",r"public boolean canPlaceItem\(int, net\.minecraft\.world\.item\.ItemStack\);",
        r"public void setItem\(int, net\.minecraft\.world\.item\.ItemStack\);",r"public net\.minecraft\.world\.item\.ItemStack getItem\(int\);"),
      "immersive_aircraft.entity.inventory.VehicleInventoryDescription":(r"public java\.util\.List<.*SlotDescription> getSlots\(java\.lang\.String\);",),
      "immersive_aircraft.entity.inventory.slots.SlotDescription":(r"public int index\(\);",r"public java\.lang\.String type\(\);"),
    }
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        for cls,pats in checks.items():
            r.need(names.count(cls.replace(".","/")+".class")==1)
            out=subprocess.run([str(java/'bin/javap'),'-public','-classpath',str(path),cls],check=True,capture_output=True,text=True,
                timeout=20,stdin=subprocess.DEVNULL,env={'HOME':str(lab/'home'),'JAVA_HOME':str(java),'PATH':f'{java}/bin:/usr/bin:/bin','LANG':'C.UTF-8'}).stdout
            for pat in pats:r.need(sum(bool(re.fullmatch(pat,row.strip())) for row in out.splitlines())==1)
        for entity,seats in (("biplane",1),("airship",2)):
            member=f"data/immersive_aircraft/aircraft/{entity}.json"
            r.need(names.count(member)==1 and z.getinfo(member).file_size<=65536)
            data=json.loads(z.read(member))
            r.need(len(data["passengerPositions"])==seats and sum(s.get("type")=="boiler" for s in data["inventorySlots"])==1)
    print("TLC_CIVILAIR_EXACT_ARTIFACT_ABI_PASS mods=1 civilian_types=2 boiler_slots=2",flush=True)
def prefetch(lab,java):
    d=lab/'installed';d.mkdir();jar=d/'installer.jar'
    r.exclusive(jar,r.fetch(r.INSTALLER,'maven.neoforged.net',32<<20));r.need(r.sha(jar)==r.INSTALLER_HASH)
    with (lab/'install-private.log').open('xb') as f:
        q=subprocess.run([str(java/'bin/java'),'-jar','installer.jar','--installServer'],cwd=d,stdin=subprocess.DEVNULL,
            stdout=f,stderr=subprocess.STDOUT,timeout=420,env={'HOME':str(lab/'home'),'JAVA_HOME':str(java),'PATH':f'{java}/bin:/usr/bin:/bin','LANG':'C.UTF-8'})
    r.need(q.returncode==0 and (d/r.ARGS).is_file() and r.sha(jar)==r.INSTALLER_HASH)
    p=lab/NAME;r.exclusive(p,r.fetch(URL,'cdn.modrinth.com',PIN[0]));pinned(p)
    return d,p
def props():
    return {'level-name':WORLD,'level-seed':'407170','level-type':'minecraft:flat','generate-structures':'false',
      'generator-settings':json.dumps({'biome':'minecraft:plains','layers':[{'block':'minecraft:bedrock','height':1},{'block':'minecraft:dirt','height':1},{'block':'minecraft:grass_block','height':1}],'structure_overrides':[]},separators=(',',':')),
      'server-ip':'127.0.0.1','server-port':'0','online-mode':'true','white-list':'true','enforce-whitelist':'true','enable-rcon':'false','enable-query':'false','enable-status':'false',
      'enable-jmx-monitoring':'false','difficulty':'peaceful','spawn-monsters':'false','spawn-animals':'false','spawn-npcs':'false','view-distance':'4','simulation-distance':'4','max-players':'1',
      'gamemode':'adventure','force-gamemode':'true','spawn-protection':'0'}
def mkdir_root(parent,nonce,d,mod,host):
    root=parent/(WORLD+'-'+nonce);root.mkdir(mode=0o700)
    shutil.copytree(d/'libraries',root/'libraries');(root/'mods').mkdir();(root/'home').mkdir()
    shutil.copyfile(mod,root/'mods'/NAME);pinned(root/'mods'/NAME)
    shutil.copyfile(host,root/'mods'/host.name);r.need(r.sha(root/'mods'/host.name)==r.sha(host))
    r.need({p.name for p in (root/'mods').iterdir()}=={NAME,host.name})
    for n,raw in {'server.properties':''.join(f'{k}={v}\n' for k,v in props().items()),'ops.json':'[]\n','whitelist.json':'[]\n','eula.txt':'eula=true\n'}.items():r.exclusive(root/n,raw.encode('ascii'))
    r.need(not (root/WORLD).exists());return root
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
def run(root,nonce,java,mode,g):
    cmd=['timeout','--kill-after=15s','240s','sudo','-n','unshare','--net','--pid','--fork','--kill-child','--mount-proc',
      '/bin/bash','-c',NS,'isolated-civilair',str(os.getuid()),str(os.getgid()),str(root/'home'),str(java),str(root),nonce,mode]
    log=root/'civilair-private.log';began=time.monotonic();abort=False
    def limit():resource.setrlimit(resource.RLIMIT_FSIZE,(64<<20,64<<20));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    with log.open('xb') as out:
        proc=subprocess.Popen(cmd,stdout=out,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,close_fds=True,start_new_session=True,preexec_fn=limit,
          env={'HOME':str(root/'home'),'JAVA_HOME':str(java),'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'})
        try:
            while proc.poll() is None:
                if log.stat().st_size>a.MAX_LOG or time.monotonic()-began>260:abort=True;break
                if (root/WORLD).exists():g.world_budget(root/WORLD)
                time.sleep(.5)
        finally:
            if proc.poll() is None or group_exists(proc.pid):abort=True;stop_group(proc)
        r.need(not abort and not group_exists(proc.pid))
    with log.open('rb') as f:raw=f.read(a.MAX_LOG+1)
    ok,reason,matched=a.parse(raw,proc.returncode,mode)
    if not ok:
        print(f"TLC_CIVILAIR_RUN_NOT_PROVEN mode={mode} reason={reason} matched={matched}",flush=True);raise RuntimeError('proof refused')
    for mark in a.markers(mode):print(mark,flush=True)
    return raw,proc.returncode
def journal(root,name,g):
    return g.secure_read(root/name,256)
def clone_world(target,files):
    target.mkdir(mode=0o700)
    payload=a.without_root_lock(files)
    for n,b in sorted(payload.items()):
        r.need(a.allowed_world(n));p=target/n;p.parent.mkdir(parents=True,exist_ok=True);r.exclusive(p,b)
    # No session.lock copied. Re-read all copied bytes against the exact stopped source before cold.
    r.need({n:r.sha(p) for n,p in r.files(target).items()}=={n:a.sha(b) for n,b in payload.items()})
def verify_inputs(root,host,lib):
    pinned(root/'mods'/NAME)
    r.need({p.name for p in (root/'mods').iterdir()}=={NAME,host.name}
           and r.sha(root/'mods'/host.name)==r.sha(host) and r.index(root/'libraries',900<<20)==lib)
def git(*args):
    return subprocess.run(['git',*args],cwd=c.REPO,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,check=True,timeout=10).stdout.rstrip('\n')
def host_gate(lab,export):
    e=os.environ
    r.need(e.get('TLC_CIVILAIR_ARMED')=='yes' and e.get('GITHUB_ACTIONS')=='true' and e.get('RUNNER_ENVIRONMENT')=='github-hosted'
      and e.get('RUNNER_OS')=='Linux' and e.get('GITHUB_REPOSITORY')=='Braoux/Minecraft---The-Lost-Civilization'
      and e.get('GITHUB_ACTOR')=='Braoux' and e.get('GITHUB_TRIGGERING_ACTOR')=='Braoux' and e.get('GITHUB_RUN_ATTEMPT')=='1'
      and e.get('GITHUB_EVENT_NAME')=='push' and e.get('GITHUB_REF')==BRANCH and os.getuid()!=0)
    pin=e.get('TLC_CIVILAIR_SOURCE','');head=e.get('GITHUB_SHA','')
    r.need(re.fullmatch(r'[0-9a-f]{40}',pin) and re.fullmatch(r'[0-9a-f]{40}',head) and pin!=head)
    r.need(git('rev-parse','HEAD')==head and git('rev-list','--parents','-n1','HEAD')==head+' '+pin
           and git('diff-tree','--no-commit-id','--name-status','--no-renames','-r','HEAD')=='A\t'+WORKFLOW and not git('status','--porcelain'))
    temp=Path(e['RUNNER_TEMP']).resolve()
    for path,prefix in ((lab,'tlc-civilair-seed.'),(export,'tlc-civilair-export.')):
        r.need(path.is_absolute() and path.resolve()==path and path.parent==temp and path.name.startswith(prefix)
               and path.is_dir() and not list(path.iterdir()))
    r.need(lab!=export);return pin
def main(lab,export):
    pin=host_gate(lab,export);os.umask(0o077);g=rail_gate()
    java=Path(os.environ['JAVA_HOME_21_X64']).resolve();r.need((java/'bin/javac').is_file());r.verified(c.PINS)
    (lab/'home').mkdir();d,mod=prefetch(lab,java);abi(mod,java,lab)
    host=c.build(lab,java,d);lib=r.index(d/'libraries',900<<20);profile=c.PROFILE.read_bytes()
    # No fetch beyond this point. Only exact closed network/PID hosts.
    nonce=secrets.token_hex(16);source=mkdir_root(lab,nonce,d,mod,host)
    verify_inputs(source,host,lib)
    r.exclusive(source/'.civilair-seed-seal',f'TLC_CIVILAIR_SEED_ARM_V1\n{nonce}\n'.encode('ascii'))
    seed_log,seed_rc=run(source,nonce,java,'SEED',g);verify_inputs(source,host,lib)
    attempt=journal(source,'.civilair-seed-attempt',g);seed=journal(source,'.civilair-seed-proof',g)
    ids=a.proof(seed,None,attempt,nonce);world=a.collect_world(source/WORLD,g)
    parent=lab/'cold';parent.mkdir();cold=mkdir_root(parent,nonce,d,mod,host);verify_inputs(cold,host,lib)
    clone_world(cold/WORLD,world)
    r.exclusive(cold/'.civilair-seed-attempt',attempt);r.exclusive(cold/'.civilair-seed-proof',seed)
    r.exclusive(cold/'.civilair-cold-seal',f'TLC_CIVILAIR_COLD_V1\n{nonce}\n{ids[0]}\n{ids[1]}\n'.encode('ascii'))
    cold_log,cold_rc=run(cold,nonce,java,'COLD',g);verify_inputs(cold,host,lib)
    done=journal(cold,'.civilair-cold-done',g);r.need(a.proof(seed,done,attempt,nonce)==ids)
    r.need(journal(cold,'.civilair-seed-proof',g)==seed and journal(cold,'.civilair-seed-attempt',g)==attempt)
    a.collect_world(cold/WORLD,g);r.need(a.collect_world(source/WORLD,g)==world and journal(source,'.civilair-seed-proof',g)==seed
        and journal(source,'.civilair-seed-attempt',g)==attempt)
    # Safe private synthetic seed archive, not release; no upstream mods/libraries/logs in payload.
    archive=a.build_archive(world,host.read_bytes(),profile,seed,done,attempt,nonce,pin,seed_log,cold_log,seed_rc,cold_rc)
    r.need(archive==a.build_archive(world,host.read_bytes(),profile,seed,done,attempt,nonce,pin,seed_log,cold_log,seed_rc,cold_rc))
    out=export/'civilair-seed.zip';r.exclusive(out,archive)
    r.need(out.read_bytes()==archive and {p.name for p in export.iterdir()}=={'civilair-seed.zip'})
    print(f"TLC_CIVILAIR_SEED_COLD_ARCHIVE_PASS bytes={len(archive)} sha256={a.sha(archive)} players=0 gameplay=0 release=0",flush=True)
if __name__=='__main__':
    try:r.need(len(sys.argv)==3);main(Path(sys.argv[1]),Path(sys.argv[2]))
    except Exception:
        print("TLC_CIVILAIR_SEED_COLD_ARCHIVE_NOT_PROVEN",file=sys.stderr);raise SystemExit(2)
