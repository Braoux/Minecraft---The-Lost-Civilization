"""Compile the fixed source set against an already installed, trusted NeoForge 21.1.268 server."""
import argparse,hashlib,pathlib,subprocess
BASE=pathlib.Path(__file__).resolve().parents[2]
PACKAGE='fr/tlc/expedition/core'
NAMES=('TrialClock','SharedPhaseNotes','PhaseObservationCoordinator')
def need(ok):
 if not ok:raise RuntimeError('invalid compile preflight')
def main():
 p=argparse.ArgumentParser();p.add_argument('--installed',type=pathlib.Path,required=True);p.add_argument('--output',type=pathlib.Path,required=True);a=p.parse_args()
 root=a.installed.resolve(); out=a.output.absolute(); need(not out.exists() and not out.is_symlink());out.mkdir(mode=0o700)
 argfile=root/'libraries/net/neoforged/neoforge/21.1.268/unix_args.txt'; lines=argfile.read_text().splitlines(); module=next(l[3:] for l in lines if l.startswith('-p ')); legacy=next(l.split('=',1)[1] for l in lines if l.startswith('-DlegacyClassPath=')); fixed=['libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar','libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-universal.jar','libraries/net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar']
 refs=[root/v for v in fixed+(module+':'+legacy).split(':')];need(all(x.is_file() and x.resolve().is_relative_to(root) for x in refs))
 rt=BASE/'runtime/expedition-core/src';paths=[rt/'main/java'/PACKAGE/(name+'.java') for name in NAMES]+[rt/'minecraft/java'/PACKAGE/(n+'.java') for n in ('PhaseObservationNativeAdapter','AuthoredPhaseObservationProvider')]+[BASE/'tests/authored-provider-probe/src'/PACKAGE/'AuthoredProviderProbe.java']
 need(all(x.is_file() for x in paths));cp=':'.join(str(x) for x in refs)
 subprocess.run(['java','-m','jdk.compiler/com.sun.tools.javac.Main','-proc:none','-source','21','-target','21','-classpath',cp,'-d',str(out)]+[str(x) for x in paths],check=True)
 classes=sorted(out.rglob('*.class'));need(classes and all(x.resolve().is_relative_to(out.resolve()) for x in classes));canonical=''.join(hashlib.sha256(x.read_bytes()).hexdigest()+'  '+x.relative_to(out).as_posix()+'\n' for x in classes);print('compiled',len(classes),'classes; manifest sha256',hashlib.sha256(canonical.encode()).hexdigest())
if __name__=='__main__':main()
