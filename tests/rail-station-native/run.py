#!/usr/bin/env python3
"""Synthetic #290 exact rail station one-shot runner. Never invoke outside the approved hosted wrapper."""
import hashlib, json, os, re, resource, secrets, shutil, signal, stat, subprocess, sys, time
from pathlib import Path
from urllib.parse import urlparse
import urllib.request
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

B=Path(__file__).resolve().parent
S=B.parent.parent
J=B/'RailStationNativeProof.java'
CORE={
 'UjX6dr61':('create-1.21.1-6.0.10.jar','ef87fe5709f1ba1f5b8bb20a2925b5afb4669e178fd6d8bf10c167759eefe37a'),
 'fg9dTRz9':('sable-neoforge-1.21.1-2.0.6.jar','9c199157843bf953a47dff625fc5bb41c01a90538d35ad18e6996bbcb8a617c2'),
 'demX2roU':('create-aeronautics-bundled-1.21.1-1.3.3.jar','f430c52eedc1a20f7458c9f5b07cc212fe90869bd302c69c6dedf7b75a2a5c9f'),
}
INSTALLER='https://maven.neoforged.net/releases/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-installer.jar'
INSTALLER_HASH='6e9da1f350ab34b303ebdec2d446389bd176632d84b61f7ba52eb5a80086c8ff'
WORLD='tlc-rail-station-290'
ARGS=Path('libraries/net/neoforged/neoforge/21.1.268/unix_args.txt')
PACK=S/'lab/playable/candidates/rail290/datapack'
PACK_PINS={
 'data/tlc_rail_lab/function/install.mcfunction':'2f4b889b9e72c65ba7ed071fcfeea6cfd1655944133c209f7785083823c79a86',
 'pack.mcmeta':'8b11b6b59e1761f962b52f58bb3fb39533f8c5c970279c9592b4488d255d8abf',
}
UID=r'([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})'
NUM=r'(-?\d+\.\d+)'
MARKS=[
 'TLC_RAILSTATION290_PREFLIGHT guards=525 halo=1914 entities=0 attempt=1',
 r'TLC_RAILSTATION290_INSTALL uuid='+UID+r' blocks=204 signs=3 halo=1914 outside=1',
 r'TLC_RAILSTATION290_IDLE uuid='+UID+r' samples=21 span_ticks=20 cart_tick_span=20 cart_post_span=20',
 r'TLC_RAILSTATION290_STIMULUS lever=1 signal=[01] rail=[01] actor=0',
 r'TLC_RAILSTATION290_START_POWERED uuid='+UID+r' lever=1 signal=1 rail=1',
 r'TLC_RAILSTATION290_TRAVEL uuid='+UID+r' signed='+NUM+r' terminal_x='+NUM+r' midpoint=1 stable=21 span_ticks=20 cart_tick_span=20 cart_post_span=20 ticks=(\d+)',
 r'TLC_RAILSTATION290_FOREIGN_REFUSAL uuid='+UID+r' foreign='+UID+r' preserved=1',
 r'TLC_RAILSTATION290_RESET uuid='+UID+r' disarmed=1 admin_reposition=1',
 r'TLC_RAILSTATION290_PASS uuid='+UID+r' park_ticks=45 cart_tick_span=44 cart_post_span=44 same_uuid=1 outside=1 players=0 continuous_return=0',
]
NS='''set -euo pipefail
ip link set lo up
test "$(ip -o link show | wc -l)" -eq 1
test "$(ip -o link show | awk -F': ' '{print $2}')" = lo
test -z "$(ip -o -4 route show default)"
test -z "$(ip -o -6 route show default)"
cd "$5"
echo TLC_RAILSTATION290_NAMESPACE_LOOPBACK_ONLY
exec setpriv --reuid "$1" --regid "$2" --clear-groups --no-new-privs \
  --inh-caps=-all --ambient-caps=-all --bounding-set=-all \
  env -i HOME="$3" JAVA_HOME="$4" PATH="$4/bin:/usr/bin:/bin" LANG=C.UTF-8 \
  "$4/bin/java" -Xms1G -Xmx3G -Dtlc.qa.railStation290.armed=true \
  -Dtlc.qa.railStation290.nonce="$6" -Dtlc.qa.railStation290.root="$5" \
  @libraries/net/neoforged/neoforge/21.1.268/unix_args.txt nogui
'''

def need(v):
 if not v:raise RuntimeError('fixture guard refused')
def sha(p):
 need(p.is_file() and not p.is_symlink())
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def verified(pins):
 for f,h in pins.items():need(sha(f)==h)
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*a,**k):raise RuntimeError('unexpected fetch redirect')
def fetch(url,host,cap):
 parsed=urlparse(url)
 need(parsed.scheme=='https' and parsed.netloc==host and not parsed.query and not parsed.fragment)
 with urllib.request.build_opener(NoRedirect).open(
      urllib.request.Request(url,headers={'User-Agent':'TLC reviewed synthetic fixture/1.0'}),timeout=30) as f:
  raw=f.read(cap+1);need(len(raw)<=cap);return raw
def exclusive(p,data):
 with p.open('xb') as f:f.write(data)
def prefetch(lab,java):
 d=lab/'installed';d.mkdir()
 jar=d/'installer.jar'
 exclusive(jar,fetch(INSTALLER,'maven.neoforged.net',32<<20));need(sha(jar)==INSTALLER_HASH)
 with (lab/'install-private.log').open('xb') as f:
  q=subprocess.run([str(java/'bin/java'),'-jar','installer.jar','--installServer'],cwd=d,stdin=subprocess.DEVNULL,
      stdout=f,stderr=subprocess.STDOUT,timeout=420,
      env={'HOME':str(lab/'home'),'JAVA_HOME':str(java),'PATH':f'{java}/bin:/usr/bin:/bin','LANG':'C.UTF-8'})
 need(q.returncode==0 and (d/ARGS).is_file() and sha(jar)==INSTALLER_HASH)
 mods=lab/'core';mods.mkdir()
 for version,(name,h) in CORE.items():
  data=json.loads(fetch('https://api.modrinth.com/v2/version/'+version,'api.modrinth.com',1<<20))
  need(data['id']==version and 'neoforge' in data['loaders'] and '1.21.1' in data['game_versions'])
  matches=[f for f in data['files'] if f['filename']==name];need(len(matches)==1)
  info=matches[0];url=info['url'];need(urlparse(url).path.endswith('/'+name))
  raw=fetch(url,'cdn.modrinth.com',64<<20)
  need(len(raw)==info['size'] and hashlib.sha512(raw).hexdigest()==info['hashes']['sha512'])
  exclusive(mods/name,raw);need(sha(mods/name)==h)
 return d,mods

def files(root,limit=256<<20):
 need(root.is_dir() and not root.is_symlink())
 result={};ct=size=0
 for p in sorted(root.rglob('*')):
  ct+=1;need(ct<=4096)
  st=p.lstat();need(stat.S_ISDIR(st.st_mode) or stat.S_ISREG(st.st_mode))
  if stat.S_ISREG(st.st_mode):
   size+=st.st_size;need(size<=limit and st.st_size<=64<<20 and st.st_nlink==1);result[p.relative_to(root).as_posix()]=p
 return result
def index(root,limit=256<<20):return {n:sha(p) for n,p in files(root,limit).items()}

def pack_ok(root):
 need(index(root,1<<20)==PACK_PINS)
 expected={root}
 for name in PACK_PINS:
  expected.update(x for x in (root/name).parents if x.is_relative_to(root))
 need({root,*[x for x in root.rglob('*') if x.is_dir()]}==expected)

def build(lab,java,d):
 # Exact NeoForge #222 classpath recipe, no Gradle launch or moddev runtime remapping.
 lines=(d/ARGS).read_text().splitlines();module=next(l[3:] for l in lines if l.startswith('-p '));legacy=next(l.split('=',1)[1] for l in lines if l.startswith('-DlegacyClassPath='))
 fixed=['libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar','libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-universal.jar',
 'libraries/net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar']
 refs=[d/x for x in fixed+(module+':'+legacy).split(':')]
 need(all(p.is_file() and p.resolve().is_relative_to(d) for p in refs))
 classes=lab/'classes';classes.mkdir()
 with (lab/'compile-private.log').open('xb') as f:
  q=subprocess.run([str(java/'bin/javac'),'-proc:none','--release','21','-classpath',':'.join(map(str,refs)),'-d',str(classes),str(J)],
     stdout=f,stderr=subprocess.STDOUT,timeout=120)
 if q.returncode!=0:
  raw=(lab/'compile-private.log').read_bytes()[:65536]
  categories=[name for name,needle in [('symbol',b'cannot find symbol'),('syntax',b'expected'),('type',b'incompatible types'),('access',b'private access'),('classpath',b'does not exist')] if needle in raw]
  print('TLC_RAILSTATION290_COMPILE_FAILED categories='+','.join(categories or ['other']),flush=True)
 need(q.returncode==0)
 cs=files(classes,8<<20)
 need('fr/tlc/proof/RailStationNativeProof.class' in cs and all(
    n.endswith('.class') and n.startswith('fr/tlc/proof/RailStationNativeProof') for n in cs))
 proof=lab/'tlc-rail-station-native-proof.jar'
 with ZipFile(proof,'x',compression=ZIP_DEFLATED) as z:
  for n,p in sorted(cs.items()):z.writestr(ZipInfo(n,(1980,1,1,0,0,0)),p.read_bytes(),compress_type=ZIP_DEFLATED)
  z.writestr(ZipInfo('META-INF/neoforge.mods.toml',(1980,1,1,0,0,0)),(B/'neoforge.mods.toml').read_bytes(),compress_type=ZIP_DEFLATED)
 return proof

def mk(lab,d,mods,proof):
 nonce=secrets.token_hex(16); root=lab/(WORLD+'-'+nonce);root.mkdir(mode=0o700)
 shutil.copytree(d/'libraries',root/'libraries')
 (root/'mods').mkdir();(root/'home').mkdir()
 inputs={root/'mods'/name:h for name,h in CORE.values()}
 for name,h in CORE.values():shutil.copyfile(mods/name,root/'mods'/name)
 shutil.copyfile(proof,root/'mods'/proof.name);inputs[root/'mods'/proof.name]=sha(proof)
 verified(inputs)
 properties={'level-name':WORLD,'level-seed':'2902026','level-type':'minecraft:flat','generate-structures':'false',
  'generator-settings':json.dumps({'biome':'minecraft:plains','layers':[{'block':'minecraft:bedrock','height':1},{'block':'minecraft:dirt','height':1},{'block':'minecraft:grass_block','height':1}],'structure_overrides':[]},separators=(',',':')),'server-ip':'127.0.0.1',
  'server-port':'0','online-mode':'true','white-list':'true','enforce-whitelist':'true','enable-rcon':'false','enable-query':'false','enable-status':'false',
  'enable-jmx-monitoring':'false','difficulty':'peaceful','spawn-monsters':'false','spawn-animals':'false','spawn-npcs':'false','view-distance':'3','simulation-distance':'3','max-players':'1'}
 for n,raw in {'server.properties':''.join(f'{k}={v}\n' for k,v in properties.items()),'ops.json':'[]\n','whitelist.json':'[]\n',
       '.tlc-rail-station-290-proof':f'TLC_RAIL_STATION_290_V1\n{nonce}\n','eula.txt':'eula=true\n'}.items():exclusive(root/n,raw.encode())
 need(not (root/WORLD).exists())
 dp=root/WORLD/'datapacks'/'tlc_rail_lab';dp.parent.mkdir(parents=True)
 pack_ok(PACK)
 shutil.copytree(PACK,dp);pack_ok(dp)
 return root,nonce,inputs

def run(root,nonce,java):
 cmd=['timeout','--kill-after=10s','180s','sudo','-n','unshare','--net','--pid','--fork','--kill-child','--mount-proc',
      '/bin/bash','-c',NS,'isolated-campaign',str(os.getuid()),str(os.getgid()),str(root/'home'),str(java),str(root),nonce]
 log=root/'proof-private.log'; began=time.monotonic(); abort=False
 def limit():resource.setrlimit(resource.RLIMIT_FSIZE,(64<<20,64<<20))
 with log.open('xb') as out:
  proc=subprocess.Popen(cmd,stdout=out,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,close_fds=True,start_new_session=True,preexec_fn=limit)
  try:
   while proc.poll() is None:
    if log.stat().st_size>8<<20 or time.monotonic()-began>195:abort=True;break
    for p in (root/WORLD,):
     if p.exists():files(p)
    time.sleep(.5)
  finally:
   if proc.poll() is None:
    try:os.killpg(proc.pid,signal.SIGTERM)
    except ProcessLookupError:pass
    try:proc.wait(timeout=12)
    except subprocess.TimeoutExpired:
     try:os.killpg(proc.pid,signal.SIGKILL)
     except ProcessLookupError:pass
     proc.wait(timeout=10)
 with log.open('rb') as f:raw=f.read((8<<20)+1)
 marks=[line[line.index(b'TLC_RAILSTATION290_'):].strip().decode('ascii','strict') for line in raw.splitlines() if b'TLC_RAILSTATION290_' in line and b'TLC_RAILSTATION290_NAMESPACE_LOOPBACK_ONLY' not in line]
 valid=(not abort and proc.returncode==0 and len(raw)<=8<<20 and len(marks)==len(MARKS)
      and all(re.fullmatch(pattern,actual) for pattern,actual in zip(MARKS,marks,strict=True))
      and raw.splitlines().count(b'TLC_RAILSTATION290_NAMESPACE_LOOPBACK_ONLY')==1 and b'joined the game' not in raw and b'logged in with entity id' not in raw)
 if valid:
  groups=[re.fullmatch(pattern,actual).groups() for pattern,actual in zip(MARKS,marks,strict=True)]
  identity=groups[1][0];signed=float(groups[5][1]);end=float(groups[5][2]);ticks=int(groups[5][3])
  valid=(all(groups[n][0]==identity for n in (2,4,5,6,7,8)) and groups[6][1]!=identity
    and identity!='00000000-0000-0000-0000-000000000000' and groups[6][1]!='00000000-0000-0000-0000-000000000000'
    and signed>=15.0 and 219.0<=end<=224.0 and abs((end-201.5)-signed)<0.00003 and 21<=ticks<=180)
 if not valid:
  extra=[r'TLC_RAILSTATION290_LAST uuid='+UID+r' signed='+NUM+r' x='+NUM+r' speed2='+NUM+r' stable=\d+ cart_ticks=\d+ cart_posts=\d+ lever=[01] signal=[01] rail=[01]',
         r'TLC_RAILSTATION290_INCONCLUSIVE phase=\d+', r'TLC_RAILSTATION290_ENTITY_TICK_GAP phase=\d+ prior=\d+ actual=\d+ post_prior=\d+ post_actual=\d+ same_game_tick=[01]', 'TLC_RAILSTATION290_REFUSED','TLC_RAILSTATION290_CLEANUP_FAILED']
  for mark in marks[:20]:
   if any(re.fullmatch(pattern,mark) for pattern in MARKS+extra):print('TLC_RAILSTATION290_DIAGNOSTIC_ONLY '+mark,flush=True)
  print(f'TLC_RAILSTATION290_RUN_FAILED exit={proc.returncode} aborted={int(abort)}',flush=True)
 need(valid)
 for mark in marks:print(mark,flush=True)

def digest(root):
 dp=root/WORLD/'datapacks'/'tlc_rail_lab';pack_ok(dp)
 world=index(root/WORLD)
 need('level.dat' in world and not any(p.split('/')[0] in ('playerdata','advancements','stats') for p in world))
 return world

def main():
 need(os.environ.get('TLC_RAILSTATION290_ARMED')=='yes' and os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted'
   and os.environ.get('GITHUB_REPOSITORY')=='Braoux/Minecraft---The-Lost-Civilization' and os.getuid()!=0 and len(sys.argv)==2)
 os.umask(0o077)
 lab=Path(sys.argv[1]);need(lab.resolve()==lab and lab.is_dir() and not list(lab.iterdir()))
 java=Path(os.environ['JAVA_HOME_21_X64']).resolve();need((java/'bin/javac').is_file())
 (lab/'home').mkdir()
 pack_ok(PACK)
 d,mods=prefetch(lab,java); proof=build(lab,java,d)
 # Only after prefetch closes do we proceed to the isolated, credential-free launches.
 lib=index(d/'libraries',900<<20)
 source,nonce,src_pins=mk(lab,d,mods,proof)
 need(index(source/'libraries',900<<20)==lib)
 run(source,nonce,java);verified(src_pins)
 need(index(source/'libraries',900<<20)==lib)
 digest(source);pack_ok(PACK)
 marker=source/'.attempt-consumed'
 need(marker.is_file() and not marker.is_symlink() and marker.read_bytes()==b'ONE EXACT RAIL INSTALL ATTEMPT\n')
 print('TLC_RAILSTATION290_COMPLETE actual_installer=1 clean_saved=1 players=0 cold_read=0 continuous_return=0',flush=True)

if __name__=='__main__':
 try:main()
 except Exception:
  print('TLC_RAILSTATION290_NOT_PROVEN (guard, build, fetch or native stage)',file=sys.stderr)
  raise SystemExit(2)
