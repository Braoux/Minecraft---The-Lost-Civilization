"""Local disposable #222 synthetic native seam. Do not execute arbitrary classes or existing worlds."""
import argparse,hashlib,json,os,pathlib,re,resource,secrets,shutil,signal,subprocess,sys,time,zipfile
B=pathlib.Path(__file__).resolve().parent
CORE={'create-1.21.1-6.0.10.jar':'ef87fe5709f1ba1f5b8bb20a2925b5afb4669e178fd6d8bf10c167759eefe37a','create-aeronautics-bundled-1.21.1-1.3.3.jar':'f430c52eedc1a20f7458c9f5b07cc212fe90869bd302c69c6dedf7b75a2a5c9f','sable-neoforge-1.21.1-2.0.6.jar':'9c199157843bf953a47dff625fc5bb41c01a90538d35ad18e6996bbcb8a617c2'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def need(ok):
 if not ok:raise RuntimeError('seam preflight refused')
def make_root(scratch,mode,installed,mods,classes):
 nonce=secrets.token_hex(16); root=scratch/('tlc-seam-fixture-'+nonce);root.mkdir(mode=0o700);need(root.resolve()==root and not root.is_symlink() and list(root.iterdir())==[])
 shutil.copytree(installed/'libraries',root/'libraries');(root/'mods').mkdir(mode=0o700)
 for n,h in CORE.items():need(sha(mods/n)==h);shutil.copyfile(mods/n,root/'mods'/n)
 jar=root/'mods/tlc-atlas-seam-proof.jar'
 with zipfile.ZipFile(jar,'x',compression=zipfile.ZIP_DEFLATED) as z:
  for f in sorted(classes.rglob('*.class')):
   need(f.is_file() and not f.is_symlink());z.writestr(zipfile.ZipInfo(str(f.relative_to(classes)),(1980,1,1,0,0,0)),f.read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
  z.writestr(zipfile.ZipInfo('META-INF/neoforge.mods.toml',(1980,1,1,0,0,0)),(B/'resources/META-INF/neoforge.mods.toml').read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
 props={'level-name':'tlc-seam-fixture','level-seed':'424245','level-type':'minecraft:normal','generate-structures':'true','server-ip':'127.0.0.1','server-port':'0','online-mode':'true','white-list':'true','enforce-whitelist':'true','enable-query':'false','enable-rcon':'false','enable-status':'false','max-players':'1','spawn-monsters':'false','difficulty':'peaceful','view-distance':'3','simulation-distance':'3'}
 (root/'server.properties').write_text(''.join(f'{k}={v}\n' for k,v in props.items()));(root/'whitelist.json').write_text('[]');(root/'ops.json').write_text('[]');(root/'eula.txt').write_text('eula=true\n');(root/'home').mkdir(mode=0o700);(root/'.tlc-seam-proof').write_text(f'TLC_ATLAS_SEAM_V1\n{nonce}\n{mode}\n');return root,nonce,jar

def boot(root,nonce,jar,mode):
 jar_hash=sha(jar);env={'HOME':str(root/'home'),'JAVA_HOME':'/usr/lib/jvm/java-21-openjdk-amd64','PATH':'/usr/lib/jvm/java-21-openjdk-amd64/bin:/usr/bin:/bin','LANG':'C.UTF-8'}
 args=['java','-Xms1G','-Xmx3G',f'-Dtlc.qa.seam.mode={mode}',f'-Dtlc.qa.seam.nonce={nonce}',f'-Dtlc.qa.seam.root={root}','@libraries/net/neoforged/neoforge/21.1.268/unix_args.txt','nogui']
 def guard():resource.setrlimit(resource.RLIMIT_FSIZE,(64*1024*1024,64*1024*1024))
 log=root/'probe.log';start=time.monotonic()
 with log.open('xb') as f:
  proc=subprocess.Popen(args,cwd=root,env=env,stdout=f,stderr=subprocess.STDOUT,start_new_session=True,preexec_fn=guard,stdin=subprocess.DEVNULL)
  try:rc=proc.wait(timeout=180)
  except subprocess.TimeoutExpired:
   os.killpg(proc.pid,signal.SIGTERM)
   try:proc.wait(timeout=8)
   except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
   rc=124
 lines=log.read_text(errors='replace').splitlines();up=mode.upper();req=sum(s.rstrip().endswith('TLC_ATLAS_SEAM REQUEST_'+up) for s in lines);matches=[re.search(r'TLC_ATLAS_SEAM PASS_'+up+r' columns=16 requested=1 full_ms=(\d+) flushed_ms=(\d+)$',s) for s in lines];matches=[m for m in matches if m];bad=sum('TLC_ATLAS_SEAM REFUSED' in s or 'TLC_ATLAS_SEAM FAILED' in s for s in lines);joins=sum('joined the game' in s for s in lines)
 need(sha(jar)==jar_hash and all(sha(root/'mods'/n)==h for n,h in CORE.items()))
 result={'mode':mode,'exit':rc,'request_markers':req,'pass_markers':len(matches),'refused_or_failed':bad,'player_join_markers':joins,'elapsed_host_ms':round((time.monotonic()-start)*1000),'jar_sha256':jar_hash};
 if len(matches)==1:result.update(full_ms=int(matches[0].group(1)),flushed_ms=int(matches[0].group(2)))
 (root/'aggregate.json').write_text(json.dumps(result,sort_keys=True));print(json.dumps(result,sort_keys=True),flush=True);return rc==0 and req==len(matches)==1 and bad==joins==0

def check(args):
 q=subprocess.run([sys.executable,'-B',str(B/'compare_native_seam.py')]+list(map(str,args)),capture_output=True,timeout=60,cwd=B.parent)
 if q.returncode!=0:print('closed disk evidence refused',flush=True);return None
 return json.loads(q.stdout)

def main():
 p=argparse.ArgumentParser();p.add_argument('--installed',type=pathlib.Path,required=True);p.add_argument('--core-mods',type=pathlib.Path,required=True);p.add_argument('--classes',type=pathlib.Path,required=True);p.add_argument('--scratch',type=pathlib.Path,required=True);p.add_argument('--accept-minecraft-eula',action='store_true');p.add_argument('--mode',choices=('stage','extend'),required=True);p.add_argument('--stage-root',type=pathlib.Path);p.add_argument('--jar-sha',required=True);a=p.parse_args();need(a.accept_minecraft_eula and re.fullmatch(r'[0-9a-f]{64}',a.jar_sha) is not None)
 installed=a.installed.resolve();mods=a.core_mods.resolve();classes=a.classes.resolve();scratch=a.scratch.resolve();need((classes/'fr/tlc/proof/AtlasSeamRuntimeProof.class').is_file());need((installed/'libraries/net/neoforged/neoforge/21.1.268/unix_args.txt').is_file())
 if a.mode=='stage':
  need(a.stage_root is None);root,nonce,jar=make_root(scratch,'stage',installed,mods,classes);print('private stage root',root,flush=True);need(sha(jar)==a.jar_sha)
  if not boot(root,nonce,jar,'stage'):return 2
  d=check(['stage',root/'tlc-seam-fixture']);
  if d is None:return 3
  (root/'disk-stage.json').write_text(json.dumps(d,sort_keys=True));print(json.dumps({k:v for k,v in d.items() if k not in ('archive_tree_pin','frontier_stage_pin')},sort_keys=True),flush=True);return 0
 need(a.stage_root is not None);src=a.stage_root.resolve();need(src.is_relative_to(scratch) and src!=scratch and (src/'disk-stage.json').is_file())
 stage_native=json.loads((src/'aggregate.json').read_text());need(stage_native.get('mode')=='stage' and stage_native.get('exit')==0 and stage_native.get('request_markers')==stage_native.get('pass_markers')==1 and stage_native.get('refused_or_failed')==stage_native.get('player_join_markers')==0 and stage_native.get('jar_sha256')==a.jar_sha and sha(src/'mods/tlc-atlas-seam-proof.jar')==a.jar_sha)
 previous=json.loads((src/'disk-stage.json').read_text());again=check(['stage',src/'tlc-seam-fixture']);need(again==previous);pin=again['archive_tree_pin'];frontier_pin=again['frontier_stage_pin'];root,nonce,jar=make_root(scratch,'extend',installed,mods,classes);print('private extension root',root,flush=True);need(sha(jar)==a.jar_sha)
 world=src/'tlc-seam-fixture';archive=root/'stage-archive.zip'
 with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED) as z:
  for f in sorted(world.rglob('*')):
   need(not f.is_symlink())
   if f.is_file():z.write(f,f.relative_to(world))
 need(archive.stat().st_size<=256*1024**2)
 dest=root/'tlc-seam-fixture';dest.mkdir(mode=0o700)
 with zipfile.ZipFile(archive) as z:
  need(z.testzip() is None and all((dest/n).resolve().is_relative_to(dest) for n in z.namelist()));z.extractall(dest)
 clone=check(['clone',world,dest,pin,frontier_pin]);need(clone and clone.get('exact_clone')==True);(root/'clone-proof.json').write_text(json.dumps(clone,sort_keys=True));print(json.dumps({'archive_bytes':archive.stat().st_size,'exact_clone':True},sort_keys=True),flush=True)
 try:
  if not boot(root,nonce,jar,'extend'):return 2
  compare=check(['compare',world,dest,pin,frontier_pin]);
  if compare is None:return 3
  (root/'disk-compare.json').write_text(json.dumps(compare,sort_keys=True));print(json.dumps(compare,sort_keys=True),flush=True);return 0
 finally:
  need(check(['stage',world])==previous)
  print('stage source reverified',flush=True)
if __name__=='__main__':raise SystemExit(main())
