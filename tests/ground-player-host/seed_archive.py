"""Reviewed hosted runner candidate. Default refuse. No network downloads.
Requires independently installed/cached exact NeoForge runtime + two build
jars in RUNNER_TEMP/tlc-ground-delivery-input, from trusted gated adapter.
No personal host, no player, no game test. The delivered world excludes all
QA mods and markers. Synthetic tests only until independently authorized.
"""
import hashlib,json,os,re,shutil,signal,stat,struct,subprocess,sys,tarfile,uuid
from pathlib import Path
BASE='7968670f22dc173b0458819993111f1ad36a6c73'
WORLD='tlc-ground-station-289'
CORE={
'create-1.21.1-6.0.10.jar':'ef87fe5709f1ba1f5b8bb20a2925b5afb4669e178fd6d8bf10c167759eefe37a',
'sable-neoforge-1.21.1-2.0.6.jar':'9c199157843bf953a47dff625fc5bb41c01a90538d35ad18e6996bbcb8a617c2',
'create-aeronautics-bundled-1.21.1-1.3.3.jar':'f430c52eedc1a20f7458c9f5b07cc212fe90869bd302c69c6dedf7b75a2a5c9f'}
PROPS={'level-name':WORLD,'level-seed':'2892026','level-type':'minecraft:flat','generate-structures':'false',
'server-ip':'127.0.0.1','server-port':'0','enable-query':'false','enable-rcon':'false','enable-status':'false',
'enable-jmx-monitoring':'false','online-mode':'true','white-list':'true','enforce-whitelist':'true','max-players':'1'}
ARGS='libraries/net/neoforged/neoforge/21.1.268/unix_args.txt'
LIMIT=2<<30; COUNT=10000; LOG=16<<20
OMIT={'.tlc-ground-prepare-started','.tlc-ground-prepare-candidate','session.lock'}
def need(ok):
    if not ok: raise ValueError('refused')
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1<<20),b''):h.update(b)
    return h.hexdigest()
# Exact bounded families for a fresh Core-only disposable world; unknown
# additions hold rather than being silently normalized or transported.
DAT={'aeronautics_unloaded_balloons.dat','neoforge_data_attachments.dat','raids.dat','raids_end.dat',
     'sable_sub_level_force_load_tickets.dat','sable_sub_level_occupancy.dat','random_sequences.dat','chunks.dat','scoreboard.dat'}
N=r'(?:0|-?[1-9][0-9]{0,5})'
REG=r'r\.'+N+r'\.'+N
def world_path(r,is_dir):
    parts=r.split('/')
    need(not any(x.casefold() in ('playerdata','advancements','stats') for x in parts) or
         (is_dir and len(parts)==1 and r in ('playerdata','advancements','stats')))
    if is_dir and r in ('playerdata','advancements','stats','datapacks','serverconfig','DIM1','DIM-1'):return
    if not is_dir and (r in OMIT or r in ('level.dat','level.dat_old','serverconfig/readme.txt')):return
    non_overworld=parts[0] in ('DIM1','DIM-1')
    if non_overworld:parts=parts[1:]
    need(bool(parts))
    if is_dir:
        need((len(parts)==1 and parts[0] in ('data','entities','region','poi','sublevels')) or
             (len(parts)==2 and parts[0]=='sublevels' and re.fullmatch(REG+r'(?:\.[0-9]{1,6})?\.[rs]',parts[1])))
    else:
        need(len(parts)==2)
        kind,name=parts
        need(not (non_overworld and kind=='sublevels'))
        need((kind=='data' and name in DAT) or
             (kind in ('entities','region','poi') and re.fullmatch(REG+r'\.mca',name)) or
             (kind=='sublevels' and re.fullmatch(REG+r'(?:\.slvlr|\.[0-9]{1,6}\.slvls)',name)))
def sable_pages(root,manifest):
    # Exact 2.0.6 4096-byte span header. Region sectors are 128 bytes,
    # storage sectors 4096. Check allocated span bounds and overlap, not NBT.
    occupied={'slvlr':0,'slvls':0}
    for r,(size,_) in manifest.items():
        if not r.startswith('sublevels/') or not r.endswith(('.slvlr','.slvls')):continue
        ext=r.rsplit('.',1)[1];sector=128 if ext=='slvlr' else 4096
        need(size>=4096 and size%sector==0)
        with (root/r).open('rb') as f:header=f.read(4096)
        need(len(header)==4096)
        spans=[]
        for (span,) in struct.iter_unpack('>I',header):
            if span==0:continue
            start=span>>8;length=span&255
            need(start>=4096//sector and length>0 and (start+length)*sector<=size)
            spans.append((start,start+length))
        spans.sort()
        need(all(a[1]<=b[0] for a,b in zip(spans,spans[1:])))
        occupied[ext]+=len(spans)
    need(all(occupied.values()))
def inventory(root, omit=False, world=True):
    need(root.is_dir() and root.resolve()==root)
    out={};total=0;aliases=set();entries=0
    for p in sorted(root.rglob('*')):
        r=p.relative_to(root).as_posix()
        entries+=1
        need(entries<=COUNT and len(r)<=300 and re.fullmatch(r'[A-Za-z0-9_./+!\-]+',r) is not None)
        need(r.casefold() not in aliases);aliases.add(r.casefold())
        st=p.lstat()
        need(not stat.S_ISLNK(st.st_mode) and not getattr(st,'st_file_attributes',0)&0x400)
        need(stat.S_ISDIR(st.st_mode) or stat.S_ISREG(st.st_mode) and st.st_nlink==1)
        if world:world_path(r,stat.S_ISDIR(st.st_mode))
        if p.is_dir():continue
        if omit and r in OMIT:continue
        if world and r=='serverconfig/readme.txt':need(st.st_size==469 and sha(p)=='b1022ab932f8f0ea0cf78d9f312e95b85a4f96f59ca430e63f9a435e512d1186')
        total+=st.st_size;need(total<=LIMIT)
        digest=sha(p);after=p.lstat()
        need((st.st_ino,st.st_size,st.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns))
        out[r]=(st.st_size,digest)
    return out
def stage_world(source, target):
    before=inventory(source)
    need(not target.exists());target.mkdir()
    wanted=inventory(source,True)
    need('level.dat' in wanted)
    for r in wanted:
        p=target/r;p.parent.mkdir(parents=True,exist_ok=True)
        with (source/r).open('rb') as src,p.open('xb') as dst:shutil.copyfileobj(src,dst,1<<20)
    need(inventory(target)==wanted and inventory(source)==before)
    return wanted
def archive(source,target):
    # Source is the cleaned copy, not the live or original seed.
    before=inventory(source)
    need(not target.exists() and 'level.dat' in before)
    with tarfile.open(target,'x:gz',format=tarfile.PAX_FORMAT) as tar:
        for r,(n,d) in sorted(before.items()):
            info=tarfile.TarInfo(r);info.size=n;info.mode=0o600
            with (source/r).open('rb') as f:tar.addfile(info,f)
    need(inventory(source)==before)
    return before
def extract_verified(path,target,expected):
    need(not target.exists());target.mkdir()
    with tarfile.open(path,'r:gz') as tar:
        seen=set()
        for member in tar:
            r=member.name
            need(r in expected and r not in seen and member.isreg() and member.size==expected[r][0]);seen.add(r)
            dest=target/r;dest.parent.mkdir(parents=True,exist_ok=True)
            with tar.extractfile(member) as a,dest.open('xb') as b:shutil.copyfileobj(a,b,1<<20)
        need(seen==set(expected))
    need(inventory(target)==expected)
PREPARE_STEPS=("scope","fresh_marker","pristine_volume","registry_states","floor","fixed_cells","signs",
 "stock_tires_and_frequencies","fresh_link_lifecycle","stock_tire_insert","link_lookup","link_frequency_first","link_frequency_second","source_components","source_brake_neutral","native_assembly","mapped_identity",
 "mapped_components","mapped_brake_neutral","mapped_layout","exclusive_candidate")
FAIL_PREPARE=re.compile(r"TLC_GROUND_PREPARE refused stage=([0-3]) step=("+"|".join(PREPARE_STEPS)+r") candidate=0$")
FAIL_COLD="TLC_GROUND_COLD refused candidate=0"
def bounded_log(path):
    if not path.is_file() or path.resolve()!=path or path.is_symlink():return None
    st=path.lstat()
    if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or st.st_size>LOG:return None
    with path.open('rb') as f:raw=f.read(LOG+1)
    after=path.lstat()
    if len(raw)>LOG or (st.st_ino,st.st_size,st.st_mtime_ns)!=(after.st_ino,after.st_size,after.st_mtime_ns):return None
    return raw.decode('utf-8','replace').splitlines()
def native_summary(path,mode,rc,group):
    # Return only fixed categories/count flags; never return a raw log line,
    # world coordinates, path, UUID, exception text or arbitrary data.
    need(mode in ('prepare','cold') and group in ('absent','refused','unknown'))
    lines=bounded_log(path)
    if lines is None:return f"mode={mode} log=unavailable group={group}"
    def has(substr):return any(substr in line for line in lines)
    failures=[]
    for line in lines:
        if m:=FAIL_PREPARE.search(line):failures.append((m[1],m[2]))
    if mode=='prepare' and len(failures)==1:
        refused='stage_'+failures[0][0]+'_step_'+failures[0][1]
    elif mode=='cold' and sum(l.endswith(FAIL_COLD) for l in lines)==1:
        refused='cold'
    elif failures or has("TLC_GROUND_PREPARE refused") or has(FAIL_COLD):refused='invalid_or_duplicate'
    else:refused='none'
    marker=('TLC_GROUND_PREPARE candidate=1 body=1 brake=4 steering_neutral=1 player=0 motion_claim=0' if mode=='prepare' else 'TLC_GROUND_COLD candidate=1 uuid_match=1 body=1 layout=53 brake=4 neutral=1 fuel_empty=1 player=0 author=0')
    marker_count=sum(l.endswith(marker) for l in lines)
    categories=[name for name,needle in (
      ('jvm_entry','Could not find or load main class'),('jvm_args','Error: could not open'),
      ('mod_loading','ModLoadingException'),('server_start','Failed to start the minecraft server'),
      ('bind','Failed to bind to port'),('server_exception','Exception in server tick loop'),
      ('namespace','unshare: unshare failed'),('sudo','sudo: a password is required'),
      ('world_lock','already locked'),('linkage','NoClassDefFoundError')) if has(needle)]
    rc_kind='zero' if rc==0 else 'nonzero' if isinstance(rc,int) else 'unknown'
    return ("mode="+mode+" log=bounded group="+group+" exit="+rc_kind+
            " terminal="+str(min(marker_count,2))+" refused="+refused+
            " clean_save="+str(int(has('All dimensions are saved')))+
            " categories="+','.join(categories or ['none']))
def checked_log(path, rc, marker):
    lines=bounded_log(path);need(rc==0 and lines is not None)
    need(sum(l.endswith(marker) for l in lines)==1)
    need(any('All dimensions are saved' in l for l in lines))
    need(not any(' logged in with entity id' in l or 'joined the game' in l or 'TLC_GROUND_PREPARE refused' in l or 'TLC_GROUND_COLD refused' in l for l in lines))
def gate():
    e=os.environ
    need(e.get('GITHUB_ACTIONS')=='true' and e.get('RUNNER_ENVIRONMENT')=='github-hosted' and e.get('RUNNER_OS')=='Linux'
         and e.get('GITHUB_REPOSITORY')=='Braoux/Minecraft---The-Lost-Civilization' and e.get('GITHUB_RUN_ATTEMPT')=='1'
         and e.get('TLC_GROUND_DELIVERY_ARMED')=='yes' and os.getuid()!=0)
    root=Path(e['RUNNER_TEMP']).resolve()
    src=root/'tlc-ground-delivery-input';work=root/'tlc-ground-delivery'
    need(src.resolve()==src and src.is_dir() and not work.exists() and not work.is_symlink())
    java=Path(e['JAVA_HOME_21_X64'])/'bin/java';need(java.is_file())
    for name in ('prepare','cold'):
        h=e.get('TLC_GROUND_'+name.upper()+'_SHA256','')
        need(re.fullmatch('[a-f0-9]{64}',h) and sha(src/f'tlc-ground-{name}.jar')==h)
    for name,h in CORE.items():need(sha(src/'mods'/name)==h)
    need({p.name for p in (src/'mods').iterdir()}==set(CORE))
    # Adapter supplies a complete externally pinned library inventory JSON.
    manifest=src/'libraries-pin.json';need(manifest.is_file())
    h=e.get('TLC_GROUND_LIBRARIES_SHA256','')
    need(re.fullmatch('[a-f0-9]{64}',h) and sha(manifest)==h)
    expected={k:tuple(v) for k,v in json.loads(manifest.read_text()).items()}
    need(inventory(src/'libraries',world=False)==expected and (src/ARGS).is_file())
    return src,work,java
def install(src, dst, mode):
    dst.mkdir();shutil.copytree(src/'libraries',dst/'libraries')
    need(inventory(dst/'libraries',world=False)==inventory(src/'libraries',world=False))
    mods=dst/'mods';mods.mkdir()
    for n,h in CORE.items():
        shutil.copyfile(src/'mods'/n,mods/n);need(sha(mods/n)==h)
    shutil.copyfile(src/f'tlc-ground-{mode}.jar',mods/f'tlc-ground-{mode}.jar')
    need(sha(mods/f'tlc-ground-{mode}.jar')==os.environ['TLC_GROUND_'+mode.upper()+'_SHA256'])
    (dst/'server.properties').write_text(''.join(f'{k}={v}\n' for k,v in PROPS.items()))
    (dst/'whitelist.json').write_text('[]\n');(dst/'ops.json').write_text('[]\n');(dst/'eula.txt').write_text('eula=true\n')
def process_group_empty(pgid):
    try:os.killpg(pgid,0)
    except ProcessLookupError:return True
    except PermissionError:return False
    return False
def owned_run(argv,cwd,out,seconds):
    # Explicit own session prevents touching the caller or another task.
    # PID-namespace teardown remains an independent existing guard. A
    # surviving group is refusal, not permission to certify after cleanup.
    q=subprocess.Popen(argv,cwd=cwd,stdin=subprocess.DEVNULL,stdout=out,stderr=subprocess.STDOUT,start_new_session=True)
    try:
        rc=q.wait(timeout=seconds)
        need(process_group_empty(q.pid))
        return rc
    finally:
        if not process_group_empty(q.pid):
            try:os.killpg(q.pid,signal.SIGKILL)
            except (ProcessLookupError,PermissionError):pass
        if q.poll() is None:
            q.wait(timeout=10)
        need(process_group_empty(q.pid))
def start(dst,java,mode,identity=None):
    world=dst/WORLD
    ns='prepare' if mode=='prepare' else 'cold'
    props=[f'-Dtlc.qa.ground289.{ns}.armed=true',f'-Dtlc.qa.ground289.{ns}.root={world}']
    if identity:props.append(f'-Dtlc.qa.ground289.cold.uuid={identity}')
    log=dst/'native.log'
    # Fixed no-network/PID host guard, clean environment, no stdin/player.
    jail='''set -eu
ip link set lo up
test "$(ip -o link show | wc -l)" -eq 1
test -z "$(ip -o -4 route show default)"
test -z "$(ip -o -6 route show default)"
ulimit -f 32768
exec setpriv --reuid "$1" --regid "$2" --clear-groups --no-new-privs --inh-caps=-all --ambient-caps=-all --bounding-set=-all env -i HOME="$3" LANG=C.UTF-8 PATH=/usr/bin:/bin "$4" -Xms1G -Xmx3G "${@:5}"
'''
    rc=None;group='unknown'
    try:
      with log.open('xb') as f:
        rc=owned_run(['timeout','--kill-after=15s','6m','sudo','-n','unshare','--net','--pid','--fork','--kill-child','--mount-proc','--','/bin/bash','-c',jail,'ground',str(os.getuid()),str(os.getgid()),str(dst),str(java),*props,'@'+ARGS,'nogui'],dst,f,390)
      group='absent'
    except Exception:
      print('TLC_GROUND_NATIVE_SUMMARY '+native_summary(log,mode,rc,'refused'),flush=True)
      raise
    print('TLC_GROUND_NATIVE_SUMMARY '+native_summary(log,mode,rc,group),flush=True)
    marker=('TLC_GROUND_PREPARE candidate=1 body=1 brake=4 steering_neutral=1 player=0 motion_claim=0' if mode=='prepare' else 'TLC_GROUND_COLD candidate=1 uuid_match=1 body=1 layout=53 brake=4 neutral=1 fuel_empty=1 player=0 author=0')
    checked_log(log,rc,marker)
STAGE='gate'
def stage(value):
    global STAGE
    STAGE=value
    print('TLC_GROUND_ARCHIVE_STAGE '+value,flush=True)
def main():
    stage('gate');src,work,java=gate();work.mkdir()
    seed=work/'seed';cold=work/'cold';clean=work/'clean'
    stage('seed_install');install(src,seed,'prepare');stage('seed_native');start(seed,java,'prepare')
    stage('seed_inventory');original=inventory(seed/WORLD)
    stage('seed_receipt');receipt=seed/WORLD/'.tlc-ground-prepare-candidate';need(receipt.stat().st_size==37)
    raw=receipt.read_text(encoding='ascii');identity=str(uuid.UUID(raw.strip()));need(raw==identity+'\n')
    stage('seed_sable_pages');sable_pages(seed/WORLD,original)
    stage('clean_copy');expected=stage_world(seed/WORLD,clean)
    stage('archive');candidate=work/'candidate-world.tar.gz';need(archive(clean,candidate)==expected)
    archive_sha=sha(candidate)
    stage('cold_install');install(src,cold,'cold');stage('cold_extract');extract_verified(candidate,cold/WORLD,expected)
    stage('cold_preflight');sable_pages(cold/WORLD,expected)
    stage('cold_native');start(cold,java,'cold',identity)
    stage('cold_inventory');sable_pages(cold/WORLD,inventory(cold/WORLD))
    stage('source_unchanged');need(inventory(seed/WORLD)==original and inventory(clean)==expected and sha(candidate)==archive_sha)
    # exclusive receipt indicates original source remained unchanged; archive
    # contains world files only, no QA jars. Cold world is never published.
    stage('exclusive_receipt');(work/'cold-qualified.json').open('x').write(json.dumps({'artifact_sha256':sha(candidate),'world_files':len(expected),'native_body':1,'same_uuid':True,'players':0,'author_in_archive':False,'playable':False})+'\n')
    print('TLC_GROUND_ARCHIVE cold_match=1 author_absent=1 player=0 playable=0')
if __name__=='__main__':
    try:main()
    except Exception:
        print('TLC_GROUND_ARCHIVE refused stage='+STAGE+' candidate=0')
        raise SystemExit(2)
