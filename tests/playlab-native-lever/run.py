#!/usr/bin/env python3
"""Synthetic #284 direct mechanism one-shot runner. Never invoke outside the approved hosted wrapper."""
import hashlib, json, os, re, resource, secrets, shutil, signal, stat, subprocess, sys, time
from pathlib import Path
from urllib.parse import urlparse
import urllib.request
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

B=Path(__file__).resolve().parent
S=B.parent.parent
J=B/'PlaylabNativeProof.java'
CORE={
 'UjX6dr61':('create-1.21.1-6.0.10.jar','ef87fe5709f1ba1f5b8bb20a2925b5afb4669e178fd6d8bf10c167759eefe37a'),
 'fg9dTRz9':('sable-neoforge-1.21.1-2.0.6.jar','9c199157843bf953a47dff625fc5bb41c01a90538d35ad18e6996bbcb8a617c2'),
 'demX2roU':('create-aeronautics-bundled-1.21.1-1.3.3.jar','f430c52eedc1a20f7458c9f5b07cc212fe90869bd302c69c6dedf7b75a2a5c9f'),
}
INSTALLER='https://maven.neoforged.net/releases/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-installer.jar'
INSTALLER_HASH='6e9da1f350ab34b303ebdec2d446389bd176632d84b61f7ba52eb5a80086c8ff'
WORLD='tlc-playlab-native-284'
ARGS=Path('libraries/net/neoforged/neoforge/21.1.268/unix_args.txt')
PACK=S/'lab/playable/datapack'
PACK_PINS={
 'data/minecraft/tags/function/tick.json':'46e2c370df7db1daa2a071b4138b3e4ad4aba7e26e7777bd760f7a2b8877c2bf',
 'data/tlc_playlab/function/build_hub.mcfunction':'f914783ab9962aedf5e806ec13857215b4f49b96eb1ce8d7b804e1decc2b8991',
 'data/tlc_playlab/function/build_station.mcfunction':'edcfbe00fb9d26a5bd4f74ca6c2c334a8b7f407fc40a221a3c06444cada3b960',
 'data/tlc_playlab/function/enter_station.mcfunction':'9ec7ade406889c9e44da937ac1eea4392347c23b41fac138dd28374a62cfc6d9',
 'data/tlc_playlab/function/install.mcfunction':'6948da6c7b6b557dfafc7637bd5f2934b36f5d010e23c6521022a19816727710',
 'data/tlc_playlab/function/private/finish_install.mcfunction':'ba5aa0cae18fe9e07247e9edf5cc0ea0502898525cd9ea001bb3eeb441c1f472',
 'data/tlc_playlab/function/private/install.mcfunction':'50f2f6a0a4a1018ff6eb64c42f06f8ed3738c763f073b53ee97df8b0e085cade',
 'data/tlc_playlab/function/reset_station.mcfunction':'c4808ee417e86ecb4a5ac7e4e5eaf62edc57630a1c18af456751d812211b58fd',
 'data/tlc_playlab/function/return_hub.mcfunction':'0ffd753f4a6f9599107266ec64579c36b4967c984b77190e8fbc50ed83e18af4',
 'data/tlc_playlab/function/smoke_layout.mcfunction':'3080b29be94d32169979d281142c4ee1d464c29668362c5a9867d0287a5eaf9e',
 'data/tlc_playlab/function/smoke.mcfunction':'dafc2950263547ec04ba8569dcf3779a5d8f0e09e84930a19baed1224483c532',
 'data/tlc_playlab/function/tick.mcfunction':'bd50c12b1a12e27197841f2a57e32808586ba2acbf1b7602f69fe1b044d98ba5',
 'pack.mcmeta':'51f9578635af0c826549d6f5cf07af249c02e75721562006ba2ffd2d31b19f94',
}
STAGE_MARKS=[
 'TLC_284_NATIVE_INSTALL_REQUESTED',
 'TLC_284_NATIVE_LAYOUT layout=36 signs=6 fresh_scores=2',
 r'TLC_284_NATIVE_RPM phase=1 active=1 flow=-?\d+ wheel=-?[\d.]+ upstream=-?[\d.]+ clutch=-?[\d.]+ downstream=-?[\d.]+ end=-?[\d.]+ fresh_scores=6',
 'TLC_284_NATIVE_RESET_WITNESS hub_preserved=1 station_restored=1 pad_travel=0',
 r'TLC_284_NATIVE_RPM phase=2 active=1 flow=-?\d+ wheel=-?[\d.]+ upstream=-?[\d.]+ clutch=-?[\d.]+ downstream=-?[\d.]+ end=-?[\d.]+ fresh_scores=6',
 'TLC_284_NATIVE_STIMULUS_BEGIN phase=3 target=1 lever=0 neighbor_signal=0',
 r'TLC_284_NATIVE_STIMULUS_END phase=3 target=1 lever=1 neighbor_signal=1 clutch_powered=[01] support_signal=\d+',
 r'TLC_284_NATIVE_OBSERVATION when=first phase=3 expected_active=0 lever=[01] clutch_powered=[01] neighbor_signal=[01] support_signal=\d+ score_wheel=-?\d+ score_flow=-?\d+ actual_flow=-?\d+ score_upstream=-?\d+ score_downstream=-?\d+ score_clutchoff=-?\d+ score_clutchon=-?\d+ generated=-?[\d.]+ wheel=-?[\d.]+ upstream=-?[\d.]+ clutch=-?[\d.]+ cog=-?[\d.]+ shaft=-?[\d.]+ end=-?[\d.]+',
 r'TLC_284_NATIVE_RPM phase=3 active=0 flow=-?\d+ wheel=-?[\d.]+ upstream=-?[\d.]+ clutch=-?[\d.]+ downstream=-?[\d.]+ end=-?[\d.]+ fresh_scores=6',
 'TLC_284_NATIVE_STIMULUS_BEGIN phase=4 target=0 lever=1 neighbor_signal=1',
 r'TLC_284_NATIVE_STIMULUS_END phase=4 target=0 lever=0 neighbor_signal=0 clutch_powered=[01] support_signal=\d+',
 r'TLC_284_NATIVE_OBSERVATION when=first phase=4 expected_active=1 lever=[01] clutch_powered=[01] neighbor_signal=[01] support_signal=\d+ score_wheel=-?\d+ score_flow=-?\d+ actual_flow=-?\d+ score_upstream=-?\d+ score_downstream=-?\d+ score_clutchoff=-?\d+ score_clutchon=-?\d+ generated=-?[\d.]+ wheel=-?[\d.]+ upstream=-?[\d.]+ clutch=-?[\d.]+ cog=-?[\d.]+ shaft=-?[\d.]+ end=-?[\d.]+',
 r'TLC_284_NATIVE_RPM phase=4 active=1 flow=-?\d+ wheel=-?[\d.]+ upstream=-?[\d.]+ clutch=-?[\d.]+ downstream=-?[\d.]+ end=-?[\d.]+ fresh_scores=6',
 r'TLC_284_NATIVE_RPM phase=5 active=1 flow=-?\d+ wheel=-?[\d.]+ upstream=-?[\d.]+ clutch=-?[\d.]+ downstream=-?[\d.]+ end=-?[\d.]+ fresh_scores=6',
 'TLC_284_NATIVE_PASS_STAGE layout=36 signs=6 fresh_scores=1 active_stop_resume_reset=1 pad_travel=0']
CLONE_MARKS=[STAGE_MARKS[2], 'TLC_284_NATIVE_PASS_CLONE layout=36 signs=6 fresh_scores=1 active=1 pad_travel=0']
NS='''set -euo pipefail
ip link set lo up
test "$(ip -o link show | wc -l)" -eq 1
test "$(ip -o link show | awk -F': ' '{print $2}')" = lo
test -z "$(ip -o -4 route show default)"
test -z "$(ip -o -6 route show default)"
cd "$5"
echo TLC_284_NATIVE_NAMESPACE_LOOPBACK_ONLY
exec setpriv --reuid "$1" --regid "$2" --clear-groups --no-new-privs \
  --inh-caps=-all --ambient-caps=-all --bounding-set=-all \
  env -i HOME="$3" JAVA_HOME="$4" PATH="$4/bin:/usr/bin:/bin" LANG=C.UTF-8 \
  "$4/bin/java" -Xms1G -Xmx3G -Dtlc.qa.playlab284.mode="$6" \
  -Dtlc.qa.playlab284.nonce="$7" -Dtlc.qa.playlab284.root="$5" \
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
  print('TLC_284_NATIVE_COMPILE_FAILED categories='+','.join(categories or ['other']),flush=True)
 need(q.returncode==0)
 cs=files(classes,8<<20)
 need('fr/tlc/proof/PlaylabNativeProof.class' in cs and all(
    n.endswith('.class') and n.startswith('fr/tlc/proof/PlaylabNativeProof') for n in cs))
 proof=lab/'tlc-playlab-native-proof.jar'
 with ZipFile(proof,'x',compression=ZIP_DEFLATED) as z:
  for n,p in sorted(cs.items()):z.writestr(ZipInfo(n,(1980,1,1,0,0,0)),p.read_bytes(),compress_type=ZIP_DEFLATED)
  z.writestr(ZipInfo('META-INF/neoforge.mods.toml',(1980,1,1,0,0,0)),(B/'neoforge.mods.toml').read_bytes(),compress_type=ZIP_DEFLATED)
 return proof

def mk(lab,mode,d,mods,proof):
 nonce=secrets.token_hex(16); root=lab/(WORLD+'-'+nonce);root.mkdir(mode=0o700)
 shutil.copytree(d/'libraries',root/'libraries')
 (root/'mods').mkdir();(root/'home').mkdir()
 inputs={root/'mods'/name:h for name,h in CORE.values()}
 for name,h in CORE.values():shutil.copyfile(mods/name,root/'mods'/name)
 shutil.copyfile(proof,root/'mods'/proof.name);inputs[root/'mods'/proof.name]=sha(proof)
 verified(inputs)
 properties={'level-name':WORLD,'level-seed':'2842026','level-type':'minecraft:flat','generate-structures':'false',
  'generator-settings':json.dumps({'biome':'minecraft:plains','layers':[{'block':'minecraft:bedrock','height':1},{'block':'minecraft:dirt','height':1},{'block':'minecraft:grass_block','height':1}],'structure_overrides':[]},separators=(',',':')),'server-ip':'127.0.0.1',
  'server-port':'0','online-mode':'true','white-list':'true','enforce-whitelist':'true','enable-rcon':'false','enable-query':'false','enable-status':'false',
  'enable-jmx-monitoring':'false','difficulty':'peaceful','spawn-monsters':'false','spawn-animals':'false','spawn-npcs':'false','view-distance':'3','simulation-distance':'3','max-players':'1'}
 for n,raw in {'server.properties':''.join(f'{k}={v}\n' for k,v in properties.items()),'ops.json':'[]\n','whitelist.json':'[]\n',
       '.tlc-284-native-proof':f'TLC_PLAYLAB_NATIVE_284_V1\n{nonce}\n{mode}\n','eula.txt':'eula=true\n'}.items():exclusive(root/n,raw.encode())
 need(not (root/WORLD).exists())
 if mode=='stage':
  dp=root/WORLD/'datapacks'/'tlc_playlab';dp.parent.mkdir(parents=True)
  pack_ok(PACK)
  shutil.copytree(PACK,dp);pack_ok(dp)
 return root,nonce,inputs

def run(root,nonce,mode,java):
 cmd=['timeout','--kill-after=10s','180s','sudo','-n','unshare','--net','--pid','--fork','--kill-child','--mount-proc',
      '/bin/bash','-c',NS,'isolated-campaign',str(os.getuid()),str(os.getgid()),str(root/'home'),str(java),str(root),mode,nonce]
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
 marks=[line[line.index(b'TLC_284_NATIVE_'):].strip().decode('ascii','strict') for line in raw.splitlines() if b'TLC_284_NATIVE_' in line and b'TLC_284_NATIVE_NAMESPACE_LOOPBACK_ONLY' not in line]
 want=STAGE_MARKS if mode=='stage' else CLONE_MARKS
 valid=(not abort and proc.returncode==0 and len(raw)<=8<<20 and len(marks)==len(want)
      and all(re.fullmatch(pattern,actual) for pattern,actual in zip(want,marks,strict=True))
      and raw.splitlines().count(b'TLC_284_NATIVE_NAMESPACE_LOOPBACK_ONLY')==1 and b'joined the game' not in raw and b'logged in with entity id' not in raw)
 if not valid:
  # Public synthetic fixture markers only; never raw log or arbitrary line.
  for mark in marks[:20]:
   if any(re.fullmatch(pattern,mark) for pattern in STAGE_MARKS+CLONE_MARKS+[r'TLC_284_NATIVE_STIMULUS_BEGIN phase=[34] target=[01] lever=[01] neighbor_signal=[01]',r'TLC_284_NATIVE_STIMULUS_END phase=[34] target=[01] lever=[01] neighbor_signal=[01] clutch_powered=[01] support_signal=\d+',r'TLC_284_NATIVE_OBSERVATION when=(?:first|last) phase=[34] expected_active=[01] lever=[01] clutch_powered=[01] neighbor_signal=[01] support_signal=\d+ score_wheel=-?\d+ score_flow=-?\d+ actual_flow=-?\d+ score_upstream=-?\d+ score_downstream=-?\d+ score_clutchoff=-?\d+ score_clutchon=-?\d+ generated=-?[\d.]+ wheel=-?[\d.]+ upstream=-?[\d.]+ clutch=-?[\d.]+ cog=-?[\d.]+ shaft=-?[\d.]+ end=-?[\d.]+',r'TLC_284_NATIVE_INCONCLUSIVE phase=\d+', 'TLC_284_NATIVE_REFUSED']):
    print('TLC_284_NATIVE_DIAGNOSTIC '+mark,flush=True)
  print(f'TLC_284_NATIVE_RUN_FAILED mode={mode} exit={proc.returncode} aborted={int(abort)}',flush=True)
 need(valid)
 for mark in marks:print(mark,flush=True)

def digest(root):
 dp=root/WORLD/'datapacks'/'tlc_playlab';pack_ok(dp)
 world=index(root/WORLD)
 need('level.dat' in world and not any(p.split('/')[0] in ('playerdata','advancements','stats') for p in world))
 return world

def main():
 need(os.environ.get('TLC_284_NATIVE_ARMED')=='yes' and os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted'
   and os.environ.get('GITHUB_REPOSITORY')=='Braoux/Minecraft---The-Lost-Civilization' and os.getuid()!=0 and len(sys.argv)==2)
 os.umask(0o077)
 lab=Path(sys.argv[1]);need(lab.resolve()==lab and lab.is_dir() and not list(lab.iterdir()))
 java=Path(os.environ['JAVA_HOME_21_X64']).resolve();need((java/'bin/javac').is_file())
 (lab/'home').mkdir()
 pack_ok(PACK)
 d,mods=prefetch(lab,java); proof=build(lab,java,d)
 # Only after prefetch closes do we proceed to the isolated, credential-free launches.
 lib=index(d/'libraries',900<<20)
 source,nonce,src_pins=mk(lab,'stage',d,mods,proof)
 need(index(source/'libraries',900<<20)==lib)
 run(source,nonce,'stage',java);verified(src_pins)
 need(index(source/'libraries',900<<20)==lib)
 base=digest(source)
 dest,nonce,dst_pins=mk(lab,'clone',d,mods,proof)
 shutil.copytree(source/WORLD,dest/WORLD)
 need(digest(dest)==base and digest(source)==base and index(dest/'libraries',900<<20)==lib)
 run(dest,nonce,'clone',java);verified(src_pins|dst_pins)
 need(digest(source)==base and index(dest/'libraries',900<<20)==lib)
 digest(dest)
 print('TLC_284_NATIVE_COMPLETE source_unchanged=1 cold_clone=1 players=0 pad_travel=0',flush=True)

if __name__=='__main__':
 try:main()
 except Exception:
  print('TLC_284_NATIVE_NOT_PROVEN (guard, build, fetch or native stage)',file=sys.stderr)
  raise SystemExit(2)
