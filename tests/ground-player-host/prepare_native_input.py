"""One-shot reviewed hosted input adapter ONLY; does not launch Minecraft."""
import hashlib,json,os,re,resource,selectors,signal,subprocess,sys,time
from pathlib import Path
from urllib.parse import urlparse
import urllib.request
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
import seed_archive as s
B=Path(__file__).resolve().parent
INSTALLER='https://maven.neoforged.net/releases/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-installer.jar'
INSTALLER_SHA='6e9da1f350ab34b303ebdec2d446389bd176632d84b61f7ba52eb5a80086c8ff'
VERSIONS={'UjX6dr61':'create-1.21.1-6.0.10.jar','fg9dTRz9':'sable-neoforge-1.21.1-2.0.6.jar','demX2roU':'create-aeronautics-bundled-1.21.1-1.3.3.jar'}
PINS={
 'src/prepare/java/GroundPlan.java':'d916ed3aa08e3cb6b50e25ea6f2d159072ef45110afac0d350ffe5fa6e889f0f',
 'src/prepare/java/GroundWitness.java':'45d33a85fa752548a154715618ad9c46f0027fe6f94a6e307cd87b5079f2ae01',
 'src/prepare/java/GroundStationPrepare.java':'d7aabe18f668a16dae1f177e5866f44e284ed2b53fd0819704637244c19ca2be',
 'src/prepare/resources/META-INF/neoforge.mods.toml':'a679392c58f23a3a56304b4f0ef0007331a8607ac840ae08e0bcfd1820564b0e',
 'src/cold/java/GroundPlan.java':'d916ed3aa08e3cb6b50e25ea6f2d159072ef45110afac0d350ffe5fa6e889f0f',
 'src/cold/java/GroundWitness.java':'45d33a85fa752548a154715618ad9c46f0027fe6f94a6e307cd87b5079f2ae01',
 'src/cold/java/GroundStationCold.java':'1255d9926ebe69bb24be4f11c497bc3a0d2bed059c42975897449d06da85c5fe',
 'src/cold/resources/META-INF/neoforge.mods.toml':'e7b27c77e951b4c68be33c4ca56f0964254a4c40462354808d31534f3332feff',
 'seed_archive.py':'4170616ba8365fe2cfaed5e42de81b18963c33d3223ae1bcac108638dc284da0',
}
def need(ok):
 if not ok:raise ValueError('input adapter refused')
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*_a,**_k):raise ValueError('unexpected redirect')
def fetch(url,host,cap):
 p=urlparse(url);need(p.scheme=='https' and p.netloc==host and not p.query and not p.fragment)
 with urllib.request.build_opener(NoRedirect).open(urllib.request.Request(url,headers={'User-Agent':'TLC reviewed synthetic fixture/1.0'}),timeout=30) as f:
  b=f.read(cap+1);need(len(b)<=cap);return b
def exclusive(p,data):
 with p.open('xb') as f:f.write(data)
def gate():
 e=os.environ
 need(e.get('GITHUB_ACTIONS')=='true' and e.get('RUNNER_ENVIRONMENT')=='github-hosted' and e.get('RUNNER_OS')=='Linux'
      and e.get('GITHUB_REPOSITORY')=='Braoux/Minecraft---The-Lost-Civilization' and e.get('GITHUB_RUN_ATTEMPT')=='1'
      and e.get('TLC_GROUND_NATIVE_INPUT_ARMED')=='yes' and os.getuid()!=0)
 for n,h in PINS.items():
  p=B/n;need(p.resolve()==p and p.is_file() and s.sha(p)==h)
 root=Path(e['RUNNER_TEMP']).resolve()
 dst=root/'tlc-ground-delivery-input';tmp=root/'tlc-ground-input-tmp'
 need(not dst.exists() and not dst.is_symlink() and not tmp.exists() and not tmp.is_symlink())
 java=Path(e['JAVA_HOME_21_X64']).resolve()
 need((java/'bin/java').is_file() and (java/'bin/javac').is_file())
 return dst,tmp,java
def bounded():
 # Installer writes official server jars larger than the log cap.
 resource.setrlimit(resource.RLIMIT_FSIZE,(512<<20,512<<20))
def run(argv,root,log,env,seconds):
 deadline=time.monotonic()+seconds;size=0
 with log.open('xb') as f, selectors.DefaultSelector() as selector:
  q=subprocess.Popen(argv,cwd=root,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
      env=env,preexec_fn=bounded,start_new_session=True)
  try:
   selector.register(q.stdout,selectors.EVENT_READ)
   while selector.get_map():
    remain=deadline-time.monotonic();need(remain>0)
    for k,_ in selector.select(min(1,remain)):
     chunk=os.read(k.fd,65536)
     if not chunk:selector.unregister(k.fileobj);break
     size+=len(chunk);need(size<=16<<20);f.write(chunk)
   need(q.wait(timeout=max(0.01,deadline-time.monotonic()))==0)
   try:os.killpg(q.pid,0)
   except ProcessLookupError:pass
   else:raise ValueError('unexpected surviving process group')
  finally:
   try:os.killpg(q.pid,signal.SIGKILL)
   except ProcessLookupError:pass
   if q.poll() is None:q.wait(timeout=10)
   q.stdout.close()
 need(log.stat().st_size<=16<<20)
def main():
 dst,tmp,java=gate();dst.mkdir(mode=0o700);tmp.mkdir(mode=0o700)
 home=tmp/'home';home.mkdir()
 env={'HOME':str(home),'JAVA_HOME':str(java),'PATH':f'{java}/bin:/usr/bin:/bin','LANG':'C.UTF-8'}
 installer=tmp/'installer.jar'
 exclusive(installer,fetch(INSTALLER,'maven.neoforged.net',32<<20));need(s.sha(installer)==INSTALLER_SHA)
 run([str(java/'bin/java'),'-jar',str(installer),'--installServer'],dst,tmp/'install.log',env,420)
 need(s.sha(installer)==INSTALLER_SHA and (dst/s.ARGS).is_file())
 mods=dst/'mods';mods.mkdir()
 for version,name in VERSIONS.items():
  m=json.loads(fetch('https://api.modrinth.com/v2/version/'+version,'api.modrinth.com',1<<20))
  need(m['id']==version and 'neoforge' in m['loaders'] and '1.21.1' in m['game_versions'])
  matches=[f for f in m['files'] if f['filename']==name];need(len(matches)==1)
  info=matches[0];need(urlparse(info['url']).path.endswith('/'+name))
  raw=fetch(info['url'],'cdn.modrinth.com',64<<20)
  need(len(raw)==info['size'] and hashlib.sha512(raw).hexdigest()==info['hashes']['sha512'])
  exclusive(mods/name,raw);need(s.sha(mods/name)==s.CORE[name])
 # Existing exact rail-host compile recipe against installer runtime APIs.
 lines=(dst/s.ARGS).read_text().splitlines()
 module=next(l[3:] for l in lines if l.startswith('-p '));legacy=next(l.split('=',1)[1] for l in lines if l.startswith('-DlegacyClassPath='))
 fixed=['libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar','libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-universal.jar',
 'libraries/net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar']
 refs=[dst/x for x in fixed+(module+':'+legacy).split(':')]
 need(all(p.is_file() and p.resolve()==p and p.is_relative_to(dst/'libraries') for p in refs))
 for mode in ('prepare','cold'):
  classes=tmp/mode;classes.mkdir()
  src=B/'src'/mode
  javafiles=sorted((src/'java').glob('*.java'));need(len(javafiles)==3)
  run([str(java/'bin/javac'),'-proc:none','--release','21','-classpath',':'.join(map(str,refs)),'-d',str(classes),*map(str,javafiles)],dst,tmp/(mode+'.log'),env,120)
  names={p.relative_to(classes).as_posix() for p in classes.rglob('*.class')}
  entry='GroundStationPrepare' if mode=='prepare' else 'GroundStationCold'
  need(names=={'fr/tlc/playlab/'+x+'.class' for x in (entry,'GroundPlan','GroundPlan$Cell','GroundWitness','GroundWitness$Container')})
  with ZipFile(dst/f'tlc-ground-{mode}.jar','x',compression=ZIP_DEFLATED) as z:
   for n in sorted(names):z.writestr(ZipInfo(n,(1980,1,1,0,0,0)),(classes/n).read_bytes())
   z.writestr(ZipInfo('META-INF/neoforge.mods.toml',(1980,1,1,0,0,0)),(src/'resources/META-INF/neoforge.mods.toml').read_bytes())
 manifest=s.inventory(dst/'libraries',world=False)
 exclusive(dst/'libraries-pin.json',(json.dumps(manifest,sort_keys=True)+'\n').encode())
 pins={'TLC_GROUND_LIBRARIES_SHA256':s.sha(dst/'libraries-pin.json'),
       **{f'TLC_GROUND_{m.upper()}_SHA256':s.sha(dst/f'tlc-ground-{m}.jar') for m in ('prepare','cold')}}
 exclusive(dst/'native-input-pins.json',(json.dumps(pins,sort_keys=True)+'\n').encode())
 # The separate sealed wrapper must verify provenance and explicitly supply
 # these pins. This adapter does not authorize or execute seed_archive.
 print('TLC_GROUND_NATIVE_INPUT ready=1 core=3 modules=2 minecraft=0')
if __name__=='__main__':
 try:main()
 except Exception:
  print('TLC_GROUND_NATIVE_INPUT refused ready=0')
  raise SystemExit(2)
