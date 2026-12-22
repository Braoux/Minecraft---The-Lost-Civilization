"""Compile inert host and run pure framing assertions on an already installed trusted exact server classpath."""
import argparse,pathlib,subprocess
BASE=pathlib.Path(__file__).resolve().parents[2]
PACKAGE='fr/tlc/expedition/core'
def need(ok):
 if not ok:raise RuntimeError('invalid compile preflight')
def main():
 p=argparse.ArgumentParser();p.add_argument('--installed',type=pathlib.Path,required=True);p.add_argument('--output',type=pathlib.Path,required=True);a=p.parse_args();root=a.installed.resolve();out=a.output.absolute();need(not out.exists() and not out.is_symlink());out.mkdir(mode=0o700)
 argfile=root/'libraries/net/neoforged/neoforge/21.1.268/unix_args.txt';lines=argfile.read_text().splitlines();module=next(l[3:] for l in lines if l.startswith('-p '));legacy=next(l.split('=',1)[1] for l in lines if l.startswith('-DlegacyClassPath='));fixed=['libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar','libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-universal.jar','libraries/net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar']
 refs=[root/v for v in fixed+(module+':'+legacy).split(':')];need(all(x.is_file() and x.resolve().is_relative_to(root) for x in refs));cp=':'.join(str(x) for x in refs)
 rt=BASE/'runtime/expedition-core/src';paths=[rt/'main/java'/PACKAGE/(n+'.java') for n in ('TrialClock','SharedPhaseNotes','PhaseObservationCoordinator','AudienceRevisionFence','ExpeditionAudienceRoster')]+[rt/'minecraft/java'/PACKAGE/(n+'.java') for n in ('PhaseObservationNativeAdapter','AuthoredPhaseObservationProvider','AuthoredPhaseTrialHost','AuthoredTrialConsentCommands','AuthoredTrialLabLifecycle')]+[BASE/'tests/authored-trial-host/FramingTest.java',BASE/'runtime/expedition-core/model-tests/ScopedAudienceProof.java',BASE/'runtime/expedition-core/model-tests/ExpeditionAudienceRosterTest.java'];need(all(x.is_file() for x in paths))
 subprocess.run(['java','-m','jdk.compiler/com.sun.tools.javac.Main','-proc:none','-source','21','-target','21','-classpath',cp,'-d',str(out)]+[str(x) for x in paths],check=True)
 subprocess.run(['java','-classpath',str(out)+':'+cp,'fr.tlc.expedition.core.FramingTest'],check=True)
 subprocess.run(['java','-classpath',str(out)+':'+cp,'fr.tlc.expedition.core.ScopedAudienceProof'],check=True)
 subprocess.run(['java','-classpath',str(out)+':'+cp,'fr.tlc.expedition.core.ExpeditionAudienceRosterTest'],check=True)
if __name__=='__main__':main()
