"""Disposable standard server probe; expects an already-installed official exact runtime and reviewed compiled classes."""
import argparse,hashlib,json,os,pathlib,resource,shutil,signal,subprocess,tempfile,zipfile
CORE={
 'create-1.21.1-6.0.10.jar':'ef87fe5709f1ba1f5b8bb20a2925b5afb4669e178fd6d8bf10c167759eefe37a',
 'create-aeronautics-bundled-1.21.1-1.3.3.jar':'f430c52eedc1a20f7458c9f5b07cc212fe90869bd302c69c6dedf7b75a2a5c9f',
 'sable-neoforge-1.21.1-2.0.6.jar':'9c199157843bf953a47dff625fc5bb41c01a90538d35ad18e6996bbcb8a617c2'}
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def need(ok):
 if not ok:raise RuntimeError('probe preflight refused')
def main():
 p=argparse.ArgumentParser();p.add_argument('--installed',type=pathlib.Path,required=True);p.add_argument('--core-mods',type=pathlib.Path,required=True);p.add_argument('--classes',type=pathlib.Path,required=True);p.add_argument('--scratch',type=pathlib.Path,required=True);p.add_argument('--accept-minecraft-eula',action='store_true');a=p.parse_args();need(a.accept_minecraft_eula)
 installed=a.installed.resolve(); classes=a.classes.resolve(); mods=a.core_mods.resolve(); scratch=a.scratch.resolve()
 need((installed/'libraries/net/neoforged/neoforge/21.1.268/unix_args.txt').is_file())
 need((classes/'fr/tlc/expedition/core/AuthoredProviderProbe.class').is_file())
 for n,h in CORE.items():need(digest(mods/n)==h)
 root=pathlib.Path(tempfile.mkdtemp(prefix='tlc-authored-provider-',dir=scratch));root.chmod(0o700)
 need(root.resolve()==root and not root.is_symlink() and list(root.iterdir())==[] and not (root/'TLCAuthoredProviderProbe').exists())
 print('isolated test root created',flush=True)
 shutil.copytree(installed/'libraries',root/'libraries');(root/'mods').mkdir(mode=0o700)
 for n,h in CORE.items():shutil.copyfile(mods/n,root/'mods'/n)
 jar=root/'mods/tlc-authored-provider-probe.jar'
 toml=pathlib.Path(__file__).parent/'resources/META-INF/neoforge.mods.toml'
 with zipfile.ZipFile(jar,'x',compression=zipfile.ZIP_DEFLATED) as z:
  for f in sorted(classes.rglob('*.class')):
   need(f.is_file() and not f.is_symlink());info=zipfile.ZipInfo(str(f.relative_to(classes)),(1980,1,1,0,0,0));z.writestr(info,f.read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
  info=zipfile.ZipInfo('META-INF/neoforge.mods.toml',(1980,1,1,0,0,0));z.writestr(info,toml.read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
 jarhash=digest(jar)
 props={'level-name':'TLCAuthoredProviderProbe','level-type':'minecraft:flat','generator-settings':json.dumps({'biome':'minecraft:plains','layers':[{'block':'minecraft:bedrock','height':1},{'block':'minecraft:dirt','height':1},{'block':'minecraft:grass_block','height':1}],'structure_overrides':[]},separators=(',',':')),'generate-structures':'false','server-ip':'127.0.0.1','server-port':'0','online-mode':'true','white-list':'true','enforce-whitelist':'true','enable-query':'false','enable-rcon':'false','enable-status':'false','max-players':'1','spawn-monsters':'false','difficulty':'peaceful','view-distance':'3','simulation-distance':'3'}
 (root/'server.properties').write_text(''.join(f'{k}={v}\n' for k,v in props.items()));(root/'whitelist.json').write_text('[]');(root/'ops.json').write_text('[]');(root/'eula.txt').write_text('eula=true\n');(root/'home').mkdir(mode=0o700)
 env={'HOME':str(root/'home'),'JAVA_HOME':'/usr/lib/jvm/java-21-openjdk-amd64','PATH':'/usr/lib/jvm/java-21-openjdk-amd64/bin:/usr/bin:/bin','LANG':'C.UTF-8'}
 args=['java','-Xms1G','-Xmx3G','-Dtlc.qa.authoredProvider=true','-Dtlc.qa.authoredRoot='+str(root),'@libraries/net/neoforged/neoforge/21.1.268/unix_args.txt','nogui']
 def guard():resource.setrlimit(resource.RLIMIT_FSIZE,(64*1024*1024,64*1024*1024))
 log=root/'probe.log'
 with log.open('xb') as f:
  proc=subprocess.Popen(args,cwd=root,env=env,stdout=f,stderr=subprocess.STDOUT,start_new_session=True,preexec_fn=guard,stdin=subprocess.DEVNULL)
  try:rc=proc.wait(timeout=180)
  except subprocess.TimeoutExpired:
   os.killpg(proc.pid,signal.SIGTERM)
   try:proc.wait(timeout=8)
   except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
   rc=124
 lines=log.read_text(errors='replace').splitlines(); ok=sum(s.rstrip().endswith('TLC_AUTHORED_PROVIDER_PROBE_OK STATES_RAYS_REMOTE_CONFIG') for s in lines); fail=[s.split('TLC_AUTHORED_PROVIDER_PROBE_FAILED',1)[1].strip() for s in lines if 'TLC_AUTHORED_PROVIDER_PROBE_FAILED' in s];
 need(digest(jar)==jarhash and all(digest(root/'mods'/n)==h for n,h in CORE.items()))
 result={'exit':rc,'ok_markers':ok,'failure_count':len(fail),'failure_category':fail[0][:80] if len(fail)==1 else None,'jar_sha256':jarhash,'core_hashes_verified':True,'user_count_claim':False,'native_geometry_only':True};(root/'aggregate.json').write_text(json.dumps(result));print(json.dumps(result,sort_keys=True));return 0 if rc==0 and ok==1 and not fail else 2
if __name__=='__main__':raise SystemExit(main())
