#!/usr/bin/env python3
"""Fourpost120 zero-player native station and cold witness. Inert without reviewed owner wrapper."""
import hashlib, importlib.util, json, os, re, resource, shutil, signal, stat, subprocess, sys, time
from pathlib import Path
B=Path(__file__).resolve().parent
REPO=B.parent.parent
HELPER=B.parent/'rail-station-native/run.py'
GEN=REPO/'lab/playable/candidates/fourpost120/generate_fourpost_station.py'
CONTRACT=GEN.with_name('seed-host-contract.json')
def need(b):
    if not b: raise RuntimeError('refused')
def sha(p):
    need(p.is_file() and p.resolve()==p and not p.is_symlink())
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def load(p,h,name):
    need(sha(p)==h)
    spec=importlib.util.spec_from_file_location(name,p)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
WORLD='tlc-fourpost-station-120'
PACK='tlc-fourpost-120-v2.zip'
PACK_SHA='6f5e2777ead12f8e521e272b680ce930c5770de276df2200b136372862cb87a8'
GEN_SHA='bf7225714511e3d2bf23760b0ddb50f022f67ee542c60deb8c3da11439b0ccf0'
HELPER_SHA='679c163fc6586efa371f28ecb9de6d7ee1afac08e2c51081bf7099ff22c2f116'
CONTRACT_SHA='6d6c87a600e301d8ef0ac6e8cee9690e0e785a22c3da39c4846fd4f62869bd3a'
LOG=8<<20
NS="""set -euo pipefail
ip link set lo up
test "$(ip -o link show | wc -l)" -eq 1
test "$(ip -o link show | awk -F': ' '{print $2}')" = lo
test -z "$(ip -o -4 route show default)"
test -z "$(ip -o -6 route show default)"
cd "$5"
echo TLC_FOURPOST_NAMESPACE_LOOPBACK_ONLY
exec setpriv --reuid "$1" --regid "$2" --clear-groups --no-new-privs --inh-caps=-all --ambient-caps=-all --bounding-set=-all env -i HOME="$3" JAVA_HOME="$4" PATH="$4/bin:/usr/bin:/bin" LANG=C.UTF-8 "$4/bin/java" -Xms1G -Xmx3G @libraries/net/neoforged/neoforge/21.1.268/unix_args.txt nogui
"""
def group_exists(pid):
    try:os.killpg(pid,0);return True
    except ProcessLookupError:return False
    except PermissionError:return True
def log_lines(path):
    st=path.lstat();need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size<=LOG)
    with path.open('rb') as f:raw=f.read(LOG+1)
    need(len(raw)<=LOG)
    return raw.decode('utf-8','replace').splitlines()
PREFIX=re.compile(r'\[\d\d:\d\d:\d\d\] \[Server thread/INFO\] \[minecraft/MinecraftServer\]: (.*)')
def replies(lines):return [m[1] for l in lines if (m:=PREFIX.fullmatch(l))]
def count(lines,marker):
    return sum(x==marker or x=='[Not Secure] [Server] '+marker for x in replies(lines))
def exact_tickets(lines):
    matches=[x for x in replies(lines) if x.startswith('2 force loaded chunks were found in Overworld at: ')]
    if len(matches)!=1:return False
    suffix=matches[0].split(': ',1)[1]
    return suffix in ('[1, 0], [2, 0]','[2, 0], [1, 0]')
def ordered_stop(messages):
    marks=['[Not Secure] [Server] TLC_FOURPOST_TERMINAL','Saved the game','Stopping server']
    if not all(messages.count(m)==1 for m in marks):return False
    indices=[messages.index(m) for m in marks]
    return indices==sorted(indices) and messages[indices[-1]+1:].count('ThreadedAnvilChunkStorage: All dimensions are saved')==1
def limits():resource.setrlimit(resource.RLIMIT_FSIZE,(64<<20,64<<20));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
def prefetch_bounded(root,java):
    # Reuse the official exact helper but cap the entire network/installer
    # phase, independently from per-request socket timeouts.
    script="""import hashlib,importlib.util,sys
from pathlib import Path
p=Path(sys.argv[1])
with p.open('rb') as f:actual=hashlib.file_digest(f,'sha256').hexdigest()
if actual!=sys.argv[2]:raise SystemExit(2)
sp=importlib.util.spec_from_file_location('rail_helper',p)
r=importlib.util.module_from_spec(sp);sp.loader.exec_module(r)
r.prefetch(Path(sys.argv[3]),Path(sys.argv[4]))
"""
    with (root/'prefetch-private.log').open('xb') as f:
        p=subprocess.Popen([sys.executable,'-I','-B','-c',script,str(HELPER),HELPER_SHA,str(root),str(java)],
            cwd=root,env={'HOME':str(root/'home'),'JAVA_HOME':str(java),'PATH':f'{java}/bin:/usr/bin:/bin','LANG':'C.UTF-8'},
            stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,start_new_session=True,close_fds=True,preexec_fn=limits)
        try:need(p.wait(timeout=600)==0 and not group_exists(p.pid))
        finally:
            if group_exists(p.pid):
                try:os.killpg(p.pid,signal.SIGKILL)
                except ProcessLookupError:pass
            if p.poll() is None:p.wait(timeout=10)
            need(not group_exists(p.pid))
    return root/'installed',root/'core'
def exact_roster(root,properties):
    for name in ('ops.json','whitelist.json'):
        p=root/name;need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and p.stat().st_size<=32)
        need(json.loads(p.read_bytes())==[])
    p=root/'server.properties';need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and p.stat().st_size<=65536)
    # Dedicated server rewrites properties (escaping, defaults). Exact key
    # values used by the guard must still be present; no duplicate key accepted.
    active={}
    for l in p.read_text(encoding='utf8').splitlines():
        if not l or l.startswith('#'):continue
        k,sep,v=l.partition('=');need(sep and k not in active);active[k]=v
    for k in ('server-ip','server-port','online-mode','white-list','enforce-whitelist','max-players','enable-query','enable-rcon','enable-status','enable-jmx-monitoring','level-name','level-seed','level-type','gamemode','force-gamemode'):
        need(active.get(k,'').replace('\\:',':')==properties[k])

class Console:
    def __init__(self,root,java):
        self.log=root/'native-private.log';self.out=self.log.open('xb');self.proc=None
        self.end=time.monotonic()+210
        try:
            self.proc=subprocess.Popen(['timeout','--kill-after=10s','200s','sudo','-n','unshare','--net','--pid','--fork','--kill-child','--mount-proc','/bin/bash','-c',NS,'fourpost',str(os.getuid()),str(os.getgid()),str(root/'home'),str(java),str(root)],
                cwd=root,stdin=subprocess.PIPE,stdout=self.out,stderr=subprocess.STDOUT,start_new_session=True,close_fds=True,preexec_fn=limits)
        except BaseException:self.out.close();raise
    def send(self,s):
        need(self.proc.poll() is None and time.monotonic()<self.end and '\n' not in s and len(s)<=512)
        self.proc.stdin.write((s+'\n').encode());self.proc.stdin.flush()
    def await_marker(self,marker,n=1,seconds=15):
        until=min(self.end,time.monotonic()+seconds)
        while time.monotonic()<until:
            lines=log_lines(self.log)
            need(not any(' logged in with entity id' in l or 'joined the game' in l for l in lines))
            seen=count(lines,marker)
            if seen>=n:need(seen==n);return
            need(self.proc.poll() is None);time.sleep(.1)
        raise RuntimeError('marker refused')
    def assert_command(self,condition,marker):
        self.send('execute in minecraft:overworld '+condition+' run say '+marker);self.await_marker(marker)
    def stop(self):
        self.send('save-all flush');self.await_marker('Saved the game',seconds=30);self.send('stop')
        rc=self.proc.wait(timeout=30);need(rc==0 and not group_exists(self.proc.pid))
        lines=log_lines(self.log);messages=replies(lines)
        need(lines.count('TLC_FOURPOST_NAMESPACE_LOOPBACK_ONLY')==1 and ordered_stop(messages))
        need(not any(' logged in with entity id' in l or 'joined the game' in l for l in lines))
    def close(self):
        p=self.proc
        try:
            if p is not None:
                if group_exists(p.pid):
                    try:os.killpg(p.pid,signal.SIGKILL)
                    except ProcessLookupError:pass
                if p.poll() is None:p.wait(timeout=10)
                need(not group_exists(p.pid))
        finally:
            if p is not None and p.stdin:p.stdin.close()
            self.out.close()
LOCK_SHA='51643361c79ecaef25a8de802de24f570ba25d9c2df1d22d94fade11b4f466cc'
def lock_valid(index,required):
    aliases=[p for p in index if any(x.casefold()=='session.lock' for x in p.split('/'))]
    return (aliases==['session.lock'] and index.get('session.lock')==LOCK_SHA) if required else not aliases
def exact_mods(path,r):
    need(r.index(path,128<<20)=={n:h for n,h in r.CORE.values()})
def world_index(world,r,require_lock=True):
    # This is closed-tree integrity only, not a release allowlist.
    need(world.is_dir() and world.resolve()==world)
    index=r.index(world,300<<20)
    need('level.dat' in index)
    need(not any(p.split('/')[0].casefold() in ('playerdata','advancements','stats') for p in index))
    need({p for p in index if p.startswith('datapacks/')}=={'datapacks/'+PACK})
    need(index['datapacks/'+PACK]==PACK_SHA)
    need(lock_valid(index,require_lock))
    if require_lock:need((world/'session.lock').stat().st_size==3 and (world/'session.lock').read_bytes()==b'\xe2\x98\x83')
    return index
def make_runtime(parent,name,d,mods,r,properties,raw,lib):
    root=parent/name;root.mkdir(mode=0o700)
    shutil.copytree(d/'libraries',root/'libraries');need(r.index(root/'libraries',900<<20)==lib)
    shutil.copytree(mods,root/'mods');(root/'home').mkdir()
    exact_mods(root/'mods',r)
    for n,body in {'server.properties':''.join(f'{k}={v}\n' for k,v in properties.items()),'ops.json':'[]\n','whitelist.json':'[]\n','eula.txt':'eula=true\n'}.items():r.exclusive(root/n,body.encode())
    need(not (root/WORLD).exists())
    if raw is not None:
        dp=root/WORLD/'datapacks';dp.mkdir(parents=True)
        r.exclusive(dp/PACK,raw);need(sha(dp/PACK)==PACK_SHA)
    return root
def exercise(root,java,cold):
    c=Console(root,java)
    try:
        # Exact official English dedicated startup marker is emitted once.
        # Deadline and process exit protect the polling loop.
        until=min(c.end,time.monotonic()+100)
        while time.monotonic()<until:
            if any(re.search(r'Done \([0-9.]+s\)! For help, type "help"$',l) for l in log_lines(c.log)):break
            need(c.proc.poll() is None);time.sleep(.2)
        else:raise RuntimeError('startup refused')
        c.send('list');c.await_marker('There are 0 of a max of 1 players online: ')
        c.send('forceload query');c.await_marker('No force loaded chunks were found in Overworld')
        c.send('forceload add 20 0 34 12')
        # Exact two chunk rectangle, independent presence and live polling.
        c.await_marker('Marked 2 chunks in Overworld from [1, 0] to [2, 0] to be force loaded')
        c.send('forceload query')
        until=min(c.end,time.monotonic()+15)
        while time.monotonic()<until:
            if exact_tickets(log_lines(c.log)):break
            need(c.proc.poll() is None);time.sleep(.1)
        else:raise RuntimeError('tickets refused')
        until=min(c.end,time.monotonic()+12)
        while time.monotonic()<until:
            c.send('execute in minecraft:overworld if loaded 24 -60 8 if loaded 40 -60 8 run say TLC_FOURPOST_LOADED')
            time.sleep(.5)
            if count(log_lines(c.log),'TLC_FOURPOST_LOADED'):break
        else:raise RuntimeError('loaded refused')
        # No genuine actor. Fixture installs only once; cold may never invoke installer.
        if not cold:
            c.send('execute in minecraft:overworld run function tlc_fourpost_lab:install')
            c.await_marker('TLC_FOURPOST_STATION_SEED_PASS',seconds=30)
        c.assert_command('if function tlc_fourpost_lab:check_reset','TLC_FOURPOST_COLD_STATE' if cold else 'TLC_FOURPOST_RESET_BASELINE')
        if not cold:
            # Synthetic button edge, NOT a player click. The actual tick hook sets
            # pressed with no player, then clears on release; check full reset oracle again.
            c.assert_command('unless data storage tlc_fourpost_lab:state pressed','TLC_FOURPOST_EDGE_EMPTY')
            c.send('setblock 33 -60 10 minecraft:stone_button[face=floor,facing=north,powered=true]')
            c.assert_command('if block 33 -60 10 minecraft:stone_button[powered=true]','TLC_FOURPOST_EDGE_INPUT')
            until=min(c.end,time.monotonic()+5)
            while time.monotonic()<until:
                c.send('execute if data storage tlc_fourpost_lab:state {pressed:1b} run say TLC_FOURPOST_EDGE_LATCHED')
                time.sleep(.1)
                if count(log_lines(c.log),'TLC_FOURPOST_EDGE_LATCHED'):break
            else:raise RuntimeError('edge latch refused')
            c.send('setblock 33 -60 10 minecraft:stone_button[face=floor,facing=north,powered=false]')
            until=min(c.end,time.monotonic()+5)
            while time.monotonic()<until:
                c.send('execute unless data storage tlc_fourpost_lab:state pressed run say TLC_FOURPOST_EDGE_RELEASED')
                time.sleep(.1)
                if count(log_lines(c.log),'TLC_FOURPOST_EDGE_RELEASED'):break
            else:raise RuntimeError('edge release refused')
            c.assert_command('if function tlc_fourpost_lab:check_reset','TLC_FOURPOST_EDGE_POST')
            # A native negative: missing exact powder is not a reset. Restore only
            # the known fixture slot and recheck whole state; no automatic recovery.
            c.send('item replace block 20 -60 8 container.0 with minecraft:air')
            c.assert_command('unless function tlc_fourpost_lab:check_reset','TLC_FOURPOST_RESET_NEGATIVE')
            c.send('item replace block 20 -60 8 container.0 with minecraft:redstone 1')
            c.assert_command('if function tlc_fourpost_lab:check_reset','TLC_FOURPOST_RESET_RESTORED')
            c.send('gamerule spawnRadius 0');c.send('setworldspawn 31 -60 12')
        c.send('gamerule spawnRadius');c.await_marker('Gamerule spawnRadius is currently set to: 0')
        c.assert_command('if data storage tlc_fourpost_lab:state {phase:"installed"} unless data storage tlc_fourpost_lab:state pressed','TLC_FOURPOST_TERMINAL')
        c.send('forceload remove 20 0 34 12')
        c.await_marker('Unmarked 2 chunks in Overworld from [1, 0] to [2, 0] for force loading')
        c.send('forceload query');c.await_marker('No force loaded chunks were found in Overworld',n=2)
        c.send('list');c.await_marker('There are 0 of a max of 1 players online: ',n=2)
        c.stop()
        lines=log_lines(c.log)
        need(count(lines,'TLC_FOURPOST_STATION_SEED_PASS')==(0 if cold else 1))
        need(count(lines,'TLC_FOURPOST_TERMINAL')==1)
        print('TLC_FOURPOST_NATIVE_STAGE '+('cold' if cold else 'seed')+' players=0 tickets_removed=1 clean_stop=1',flush=True)
    finally:c.close()
def main():
    e=os.environ
    need(e.get('TLC_FOURPOST_NATIVE_ARMED')=='yes' and e.get('GITHUB_ACTIONS')=='true' and e.get('RUNNER_ENVIRONMENT')=='github-hosted'
         and e.get('GITHUB_REPOSITORY')=='Braoux/Minecraft---The-Lost-Civilization' and e.get('GITHUB_RUN_ATTEMPT')=='1' and os.getuid()!=0 and len(sys.argv)==2)
    root=Path(sys.argv[1]);need(root.resolve()==root and root.parent==Path(e['RUNNER_TEMP']).resolve() and root.is_dir() and not list(root.iterdir()))
    os.umask(0o077)
    r=load(HELPER,HELPER_SHA,'rail_helper');g=load(GEN,GEN_SHA,'fourpost_gen')
    need(sha(CONTRACT)==CONTRACT_SHA);contract=json.loads(CONTRACT.read_bytes());need(contract['world']==WORLD and contract['pack_sha256']==PACK_SHA)
    raw=g.archive(g.generate());need(len(raw)==207793 and hashlib.sha256(raw).hexdigest()==PACK_SHA)
    props=dict(contract['server_properties']);props.update({'view-distance':'3','simulation-distance':'3'})
    java=Path(e['JAVA_HOME_21_X64']).resolve();need((java/'bin/java').is_file());(root/'home').mkdir()
    d,mods=prefetch_bounded(root,java);lib=r.index(d/'libraries',900<<20)
    need(sha(d/'installer.jar')==r.INSTALLER_HASH and (d/r.ARGS).is_file())
    exact_mods(mods,r)
    seed=make_runtime(root,'seed',d,mods,r,props,raw,lib);exact_roster(seed,props);exercise(seed,java,False);exact_roster(seed,props)
    before=world_index(seed/WORLD,r)
    expected={p:h for p,h in before.items() if p!='session.lock'}
    cold=make_runtime(root,'cold',d,mods,r,props,None,lib);exact_roster(cold,props)
    # Only the exact root lock is omitted. Donor full index, including root
    # lock bytes if present, must equal the original before AND after cold.
    def omit_root(dir,names):return ['session.lock'] if Path(dir)==seed/WORLD and 'session.lock' in names else []
    shutil.copytree(seed/WORLD,cold/WORLD,ignore=omit_root)
    need(world_index(cold/WORLD,r,False)==expected and world_index(seed/WORLD,r)==before)
    exercise(cold,java,True);exact_roster(cold,props)
    world_index(cold/WORLD,r)
    need(world_index(seed/WORLD,r)==before and r.index(seed/'libraries',900<<20)==lib and r.index(cold/'libraries',900<<20)==lib)
    for stage in (seed,cold):exact_mods(stage/'mods',r)
    exact_mods(mods,r)
    print('TLC_FOURPOST_SEED_AND_COLD_PASS source_unchanged=1 players=0 real_click=0 artifact=0 playable=0')
if __name__=='__main__':
    try:main()
    except Exception:
        print('TLC_FOURPOST_NATIVE_REFUSED',file=sys.stderr)
        raise SystemExit(2)
