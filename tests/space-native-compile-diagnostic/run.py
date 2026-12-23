#!/usr/bin/env python3
"""#264 compile-only diagnosis; no third-party mod fetch or server launch."""
import hashlib, json, os, re, resource, stat, subprocess, sys
from pathlib import Path
from urllib.parse import urlparse
import urllib.request

B=Path(__file__).resolve().parent
J=B.parent/'space-native-smoke'/'SpaceRuntimeProof.java'
INSTALLER='https://maven.neoforged.net/releases/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-installer.jar'
INSTALLER_HASH='6e9da1f350ab34b303ebdec2d446389bd176632d84b61f7ba52eb5a80086c8ff'
ARGS=Path('libraries/net/neoforged/neoforge/21.1.268/unix_args.txt')
STAGE='guard'
DIAGNOSTICS={
 'compiler.err.cant.resolve','compiler.err.cant.resolve.location','compiler.err.cant.resolve.location.args',
 'compiler.err.cant.resolve.args','compiler.err.cant.apply.symbol','compiler.err.cant.apply.symbols',
 'compiler.err.prob.found.req','compiler.err.incompatible.types','compiler.err.report.access',
 'compiler.err.not.def.public.cant.access','compiler.err.doesnt.exist','compiler.err.cant.access',
 'compiler.err.unreported.exception.need.to.catch.or.throw','compiler.err.expected',
 'compiler.err.illegal.start.of.expr','compiler.err.not.stmt','compiler.err.premature.eof',
 'compiler.err.method.does.not.override.superclass','compiler.err.invalid.mref',
}
def need(v):
 if not v:raise RuntimeError('compile-only guard refused')
def sha(p):
 need(p.is_file() and not p.is_symlink())
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*a,**k):raise RuntimeError('unexpected fetch redirect')
def fetch_installer():
 parsed=urlparse(INSTALLER)
 need(parsed.scheme=='https' and parsed.netloc=='maven.neoforged.net' and not parsed.query and not parsed.fragment)
 with urllib.request.build_opener(NoRedirect).open(
      urllib.request.Request(INSTALLER,headers={'User-Agent':'TLC reviewed compile-only fixture/1.0'}),timeout=30) as f:
  raw=f.read((32<<20)+1);need(len(raw)<=32<<20)
 return raw
def run_tool(cmd,cwd,log,env,timeout,file_cap):
 def cap_file():resource.setrlimit(resource.RLIMIT_FSIZE,(file_cap,file_cap))
 with log.open('xb') as f:
  return subprocess.run(cmd,cwd=cwd,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,
                        timeout=timeout,env=env,close_fds=True,preexec_fn=cap_file)
def safe_diagnostics(log,source_lines):
 # Never emit javac text: only bounded source-relative positions and reviewed codes.
 with log.open('rb') as f:raw=f.read((1<<20)+1)
 if len(raw)>1<<20:
  print('TLC_264_COMPILE_DIAGNOSTIC code=unclassified',flush=True);return
 n=0
 for line in raw.splitlines():
  m=re.fullmatch(rb'SpaceRuntimeProof\.java:([0-9]{1,3}):([0-9]{1,3}): (compiler\.err\.[a-z.]+)(?::.*)?',line)
  if not m:continue
  row,col=map(int,m.group(1,2))
  code=m.group(3).decode('ascii')
  if 1<=row<=source_lines and 1<=col<=512 and code in DIAGNOSTICS:
   print(f'TLC_264_COMPILE_DIAGNOSTIC line={row} column={col} code={code}',flush=True)
   n+=1
  if n==8:break
 if n==0:print('TLC_264_COMPILE_DIAGNOSTIC code=unclassified',flush=True)
def main():
 global STAGE
 need(os.environ.get('TLC_264_COMPILE_ARMED')=='yes'
      and os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted'
      and os.environ.get('GITHUB_REPOSITORY')=='Braoux/Minecraft---The-Lost-Civilization'
      and os.environ.get('GITHUB_REF')=='refs/heads/ci/264-compile-only-once'
      and os.environ.get('GITHUB_RUN_ATTEMPT')=='1' and os.getuid()!=0 and len(sys.argv)==2)
 os.umask(0o077)
 lab=Path(sys.argv[1]);need(lab.resolve()==lab and lab.is_dir() and not list(lab.iterdir()))
 java=Path(os.environ['JAVA_HOME_21_X64']).resolve()
 need((java/'bin/java').is_file() and (java/'bin/javac').is_file())
 need(re.fullmatch('[a-f0-9]{64}',os.environ['PROOF_SHA256']) and sha(J)==os.environ['PROOF_SHA256'] and J.stat().st_size<=128<<10)
 source_lines=len(J.read_bytes().splitlines());need(1<=source_lines<=999)
 home=lab/'home';home.mkdir()
 env={'HOME':str(home),'JAVA_HOME':str(java),'PATH':f'{java}/bin:/usr/bin:/bin','LANG':'C.UTF-8'}
 STAGE='installer_fetch';d=lab/'installed';d.mkdir()
 jar=d/'installer.jar'
 with jar.open('xb') as f:f.write(fetch_installer())
 need(sha(jar)==INSTALLER_HASH)
 STAGE='installer'
 q=run_tool([str(java/'bin/java'),'-jar','installer.jar','--installServer'],d,lab/'install-private.log',env,420,128<<20)
 need(q.returncode==0 and sha(jar)==INSTALLER_HASH and (d/ARGS).is_file())
 print('TLC_264_COMPILE_INSTALL_PASS',flush=True)
 STAGE='classpath'
 # Exact #259 and #272 classpath recipe, no moddev remapping or Gradle.
 need((d/ARGS).stat().st_size<=1<<20)
 lines=(d/ARGS).read_text().splitlines()
 modules=[l[3:] for l in lines if l.startswith('-p ')]
 legacies=[l.split('=',1)[1] for l in lines if l.startswith('-DlegacyClassPath=')]
 need(len(modules)==1 and len(legacies)==1)
 fixed=['libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar',
        'libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-universal.jar',
        'libraries/net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar']
 refs=[d/x for x in fixed+(modules[0]+':'+legacies[0]).split(':')]
 need(3<=len(refs)<=1024 and all(p.is_file() and p.resolve().is_relative_to(d) for p in refs))
 print('TLC_264_COMPILE_CLASSPATH_PASS',flush=True)
 STAGE='javac'
 classes=lab/'classes';classes.mkdir();log=lab/'compile-private.log'
 q=run_tool([str(java/'bin/javac'),'-proc:none','--release','21','-XDrawDiagnostics',
             '-classpath',':'.join(map(str,refs)),'-d',str(classes),str(J)],lab,log,env,120,16<<20)
 if q.returncode!=0:
  safe_diagnostics(log,source_lines)
  need(False)
 print('TLC_264_COMPILE_JAVAC_PASS',flush=True)
 STAGE='inventory'
 # No JAR packaging and no runtime: verify only the output of this compilation.
 seen=set();count=0
 for p in classes.rglob('*'):
  count+=1;need(count<=64)
  st=p.lstat();need(stat.S_ISDIR(st.st_mode) or stat.S_ISREG(st.st_mode))
  if stat.S_ISREG(st.st_mode):
   need(st.st_nlink==1 and st.st_size<=1<<20)
   seen.add(p.relative_to(classes).as_posix())
 need(seen=={'fr/tlc/proof/SpaceRuntimeProof.class'})
 need(sha(J)==os.environ['PROOF_SHA256'] and sha(jar)==INSTALLER_HASH)
 print('TLC_264_COMPILE_INVENTORY_PASS classes=1',flush=True)
 print('TLC_264_COMPILE_ONLY_COMPLETE runtime=0 alpha_fetched=0',flush=True)

if __name__=='__main__':
 try:main()
 except Exception:
  print(f'TLC_264_COMPILE_REFUSED stage={STAGE}',file=sys.stderr,flush=True)
  raise SystemExit(2)
