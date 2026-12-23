#!/usr/bin/env python3
"""Synthetic #268 one-shot runner. Never invoke outside the approved hosted wrapper."""
import hashlib, json, os, re, resource, secrets, shutil, signal, stat, subprocess, sys, time
from pathlib import Path
from urllib.parse import urlparse
import urllib.request
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

B=Path(__file__).resolve().parent
S=B.parent.parent
J=B/'CampaignInterruptionRuntimeProof.java'
CORE={
 'UjX6dr61':('create-1.21.1-6.0.10.jar','ef87fe5709f1ba1f5b8bb20a2925b5afb4669e178fd6d8bf10c167759eefe37a'),
 'fg9dTRz9':('sable-neoforge-1.21.1-2.0.6.jar','9c199157843bf953a47dff625fc5bb41c01a90538d35ad18e6996bbcb8a617c2'),
 'demX2roU':('create-aeronautics-bundled-1.21.1-1.3.3.jar','f430c52eedc1a20f7458c9f5b07cc212fe90869bd302c69c6dedf7b75a2a5c9f'),
}
INSTALLER='https://maven.neoforged.net/releases/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-installer.jar'
INSTALLER_HASH='6e9da1f350ab34b303ebdec2d446389bd176632d84b61f7ba52eb5a80086c8ff'
WORLD='tlc-campaign-268-fixture'
ARGS=Path('libraries/net/neoforged/neoforge/21.1.268/unix_args.txt')
DONE={'stage-none':b'TLC_268 HALT_NONE pending=1 settlement=0',
      'stage-effect':b'TLC_268 HALT_EFFECT pending=1 settlement=0',
      'stage-ambiguous':b'TLC_268 HALT_AMBIGUOUS pending=1 settlement=0',
      'clone-none':b'TLC_268 PASS_NONE pending=0 effects=0 grant=0 new_explicit=1',
      'clone-effect':b'TLC_268 PASS_EFFECT pending=0 effects=0 grant=1',
      'clone-ambiguous':b'TLC_268 PASS_AMBIGUOUS pending=1 effects=0 grant=0'}
NS='''set -euo pipefail
ip link set lo up
test "$(ip -o link show | wc -l)" -eq 1
test "$(ip -o link show | awk -F': ' '{print $2}')" = lo
test -z "$(ip -o -4 route show default)"
test -z "$(ip -o -6 route show default)"
cd "$5"
echo TLC_268_NAMESPACE_LOOPBACK_ONLY
exec setpriv --reuid "$1" --regid "$2" --clear-groups --no-new-privs \
  --inh-caps=-all --ambient-caps=-all --bounding-set=-all \
  env -i HOME="$3" JAVA_HOME="$4" PATH="$4/bin:/usr/bin:/bin" LANG=C.UTF-8 \
  "$4/bin/java" -Xms1G -Xmx3G -Dtlc.qa.campaign268.mode="$6" \
  -Dtlc.qa.campaign268.nonce="$7" -Dtlc.qa.campaign268.root="$5" \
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

def build(lab,java,d):
 # Exact NeoForge #222 classpath recipe, no Gradle launch or moddev runtime remapping.
 lines=(d/ARGS).read_text().splitlines();module=next(l[3:] for l in lines if l.startswith('-p '));legacy=next(l.split('=',1)[1] for l in lines if l.startswith('-DlegacyClassPath='))
 fixed=['libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar','libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-universal.jar',
 'libraries/net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar']
 refs=[d/x for x in fixed+(module+':'+legacy).split(':')]
 need(all(p.is_file() and p.resolve().is_relative_to(d) for p in refs))
 src=S/'runtime/expedition-core/src/main/java/fr/tlc/expedition/core'
 sources=[src/(n+'.java') for n in ('CampaignFacts','CampaignSnapshotCodec','CampaignSnapshotStore')]
 for f,env in zip(sources,['FACTS_SHA256','CODEC_SHA256','STORE_SHA256'],strict=True):need(sha(f)==os.environ[env])
 classes=lab/'classes';classes.mkdir()
 with (lab/'compile-private.log').open('xb') as f:
  q=subprocess.run([str(java/'bin/javac'),'-proc:none','--release','21','-classpath',':'.join(map(str,refs)),'-d',str(classes),str(J),*map(str,sources)],
     stdout=f,stderr=subprocess.STDOUT,timeout=120)
 need(q.returncode==0)
 cs=files(classes,8<<20)
 need('fr/tlc/proof/CampaignInterruptionRuntimeProof.class' in cs and all(
    n.endswith('.class') and (n.startswith('fr/tlc/proof/CampaignInterruptionRuntimeProof') or
    n.startswith(('fr/tlc/expedition/core/CampaignFacts','fr/tlc/expedition/core/CampaignSnapshotCodec','fr/tlc/expedition/core/CampaignSnapshotStore'))) for n in cs))
 proof=lab/'tlc-campaign-interruption-proof.jar'
 with ZipFile(proof,'x',compression=ZIP_DEFLATED) as z:
  for n,p in sorted(cs.items()):z.writestr(ZipInfo(n,(1980,1,1,0,0,0)),p.read_bytes(),compress_type=ZIP_DEFLATED)
  z.writestr(ZipInfo('META-INF/neoforge.mods.toml',(1980,1,1,0,0,0)),(B/'neoforge.mods.toml').read_bytes(),compress_type=ZIP_DEFLATED)
 return proof

def mk(lab,mode,d,mods,proof):
 nonce=secrets.token_hex(16); root=lab/(WORLD+'-'+nonce);root.mkdir(mode=0o700)
 shutil.copytree(d/'libraries',root/'libraries')
 (root/'mods').mkdir();(root/'home').mkdir(); checkpoint=root/'checkpoint';checkpoint.mkdir(mode=0o700)
 inputs={root/'mods'/name:h for name,h in CORE.values()}
 for name,h in CORE.values():shutil.copyfile(mods/name,root/'mods'/name)
 shutil.copyfile(proof,root/'mods'/proof.name);inputs[root/'mods'/proof.name]=sha(proof)
 verified(inputs)
 properties={'level-name':WORLD,'level-seed':'424268','level-type':'minecraft:normal','generate-structures':'true','server-ip':'127.0.0.1',
  'server-port':'0','online-mode':'true','white-list':'true','enforce-whitelist':'true','enable-rcon':'false','enable-query':'false','enable-status':'false',
  'enable-jmx-monitoring':'false','difficulty':'peaceful','spawn-monsters':'false','view-distance':'3','simulation-distance':'3','max-players':'1'}
 for n,raw in {'server.properties':''.join(f'{k}={v}\n' for k,v in properties.items()),'ops.json':'[]\n','whitelist.json':'[]\n',
       '.tlc-268-proof':f'TLC_CAMPAIGN_268_V1\n{nonce}\n{mode}\n','eula.txt':'eula=true\n'}.items():exclusive(root/n,raw.encode())
 need(not (root/WORLD).exists() and not list(checkpoint.iterdir()))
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
    for p in (root/WORLD,root/'checkpoint'):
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
 marks=[line.strip()[line.index(b'TLC_268 '):] for line in raw.splitlines() if b'TLC_268 ' in line]
 need(not abort and proc.returncode==(77 if mode.startswith('stage-') else 0) and len(raw)<=8<<20 and [m.rstrip() for m in marks]==[DONE[mode]]
      and raw.splitlines().count(b'TLC_268_NAMESPACE_LOOPBACK_ONLY')==1 and b'joined the game' not in raw)
 print(DONE[mode].decode(),flush=True)

def digest(root):
 checkpoint=index(root/'checkpoint',1<<20)
 need(set(checkpoint)=={'.campaign.lock','.campaign.initialized','.campaign.snapshot'})
 world=index(root/WORLD)
 need('level.dat' in world and not any(p.split('/')[0] in ('playerdata','advancements','stats') for p in world))
 return world,checkpoint,sha(root/'layout-anchor')

def main():
 need(os.environ.get('TLC_268_ARMED')=='yes' and os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted'
   and os.environ.get('GITHUB_REPOSITORY')=='Braoux/Minecraft---The-Lost-Civilization' and os.getuid()!=0 and len(sys.argv)==2)
 os.umask(0o077)
 lab=Path(sys.argv[1]);need(lab.resolve()==lab and lab.is_dir() and not list(lab.iterdir()))
 java=Path(os.environ['JAVA_HOME_21_X64']).resolve();need((java/'bin/javac').is_file())
 (lab/'home').mkdir()
 d,mods=prefetch(lab,java); proof=build(lab,java,d)
 # Only after prefetch closes do we proceed to the isolated, credential-free launches.
 lib=index(d/'libraries',900<<20)
 for category in ('none','effect','ambiguous'):
  stage='stage-'+category;clone='clone-'+category
  source,nonce,src_pins=mk(lab,stage,d,mods,proof)
  need(index(source/'libraries',900<<20)==lib)
  run(source,nonce,stage,java);verified(src_pins)
  need(index(source/'libraries',900<<20)==lib)
  base=digest(source)
  dest,nonce,dst_pins=mk(lab,clone,d,mods,proof)
  shutil.copytree(source/WORLD,dest/WORLD)
  dest_cp=dest/'checkpoint'
  for name,p in files(source/'checkpoint',1<<20).items():shutil.copyfile(p,dest_cp/name)
  shutil.copyfile(source/'layout-anchor',dest/'layout-anchor')
  need(digest(dest)==base and digest(source)==base and index(dest/'libraries',900<<20)==lib)
  run(dest,nonce,clone,java);verified(src_pins|dst_pins)
  result=digest(dest)
  need(digest(source)==base and result[2]==base[2] and index(dest/'libraries',900<<20)==lib)
  if category=='ambiguous':need(result[1]==base[1])
  else:need(result[1]['.campaign.snapshot']!=base[1]['.campaign.snapshot'])
  # Reclaim only harness-generated roots after both source integrity and result are proven.
  shutil.rmtree(dest);shutil.rmtree(source)
 print('TLC_268 COMPLETE abrupt_halts=3 cold_clones=3 source_unchanged=3',flush=True)

if __name__=='__main__':
 try:main()
 except Exception:
  print('TLC_268 NOT_PROVEN (guard, build, fetch or native stage)',file=sys.stderr)
  raise SystemExit(2)
