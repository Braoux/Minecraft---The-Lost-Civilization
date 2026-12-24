"""Exact local Java 21 compile and pure geometry checks. No game, player, network or mod JAR release."""
import argparse,hashlib,json,os,re,subprocess,tempfile,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
LOT=HERE.parents[1]
BASE='71f36eb16463fffe1d6948478ecb16da27c6e55d'
ROLE='ca9474db876af8be3ff1b1178ee064ab08a1e64057abbe52a8f92c72de60a779'
MANIFEST='b36f21de0c6422703795b9bc8e67938f355a51c52688ae45d70b21f16e78dee1'
FIXTURE='127bf13f533179e39631dc0d0176e6d3c33c7412f451eb8cca34654a52982182'
SABLE='9c199157843bf953a47dff625fc5bb41c01a90538d35ad18e6996bbcb8a617c2'
EXPECTED={'fr/tlc/expedition/core/CrewDeckPresence.class','fr/tlc/expedition/core/CrewDeckPresence$Box.class','fr/tlc/expedition/core/CrewDeckPresence$Cell.class','fr/tlc/expedition/core/CrewDeckPresence$ReadCell.class',
 'fr/tlc/expedition/core/CrewSablePresenceAdapter.class','fr/tlc/expedition/core/CrewPresenceObservation.class','fr/tlc/expedition/core/CrewPresenceObservation$Status.class',
 'fr/tlc/expedition/core/CrewDeckPresenceTest.class',
 'fr/tlc/expedition/core/CrewVoyageRoles.class','fr/tlc/expedition/core/CrewVoyageRoles$Role.class','fr/tlc/expedition/core/CrewVoyageRoles$Mode.class','fr/tlc/expedition/core/CrewVoyageRoles$Phase.class','fr/tlc/expedition/core/CrewVoyageRoles$Result.class','fr/tlc/expedition/core/CrewVoyageRoles$Fence.class','fr/tlc/expedition/core/CrewVoyageRoles$Contribution.class','fr/tlc/expedition/core/CrewVoyageRoles$Checkpoint.class','fr/tlc/expedition/core/CrewVoyageRoles$Offer.class','fr/tlc/expedition/core/CrewVoyageRoles$Snapshot.class'}
def need(ok):
    if not ok:raise ValueError('compile-only guard')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def pinned(root,n,digest):
    p=root/n;need(p.resolve()==p and p.is_file() and not p.is_symlink() and sha(p)==digest);return p

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--base',type=Path,required=True);ap.add_argument('--runtime',type=Path,required=True);ap.add_argument('--java-home',type=Path,required=True);a=ap.parse_args()
    root=a.base.resolve();runtime=a.runtime.resolve();jdk=a.java_home.resolve();java=jdk/'bin/java'
    # Read-only Git exact parent and file pins; no fetch/checkout or Git write.
    need(subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],timeout=10).decode().strip()==BASE)
    role=pinned(root,'runtime/expedition-core/src/main/java/fr/tlc/expedition/core/CrewVoyageRoles.java',ROLE)
    pinned(root,'experiments/crew-airship/balanced/crew-airship-balanced-fixture.json',FIXTURE)
    manifest=json.loads(pinned(root,'tests/crew-checkpoint-native/inputs.json',MANIFEST).read_bytes());spec={x['path']:x for x in manifest['files']};need(len(spec)==len(manifest['files'])==105)
    actual={p.relative_to(runtime).as_posix():p for d in ('libraries','mods') for p in (runtime/d).rglob('*') if p.is_file()};need(set(actual)==set(spec) and all(p.resolve()==p and not p.is_symlink() and p.stat().st_size==spec[n]['bytes'] and sha(p)==spec[n]['sha256'] for n,p in actual.items()))
    sable=pinned(runtime,'mods/sable-neoforge-1.21.1-2.0.6.jar',SABLE)
    src=LOT/'runtime/expedition-core';files=[role,src/'src/main/java/fr/tlc/expedition/core/CrewDeckPresence.java',src/'src/minecraft/java/fr/tlc/expedition/core/CrewSablePresenceAdapter.java',src/'src/main/java/fr/tlc/expedition/core/CrewPresenceObservation.java',src/'model-tests/CrewDeckPresenceTest.java']
    before={str(p):sha(p) for p in files};need(b'ACTIVATION=false;' in files[2].read_bytes())
    libs=runtime/'libraries';patched=libs/'net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar';srg=libs/'net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar'
    others=[p for p in sorted(libs.rglob('*.jar')) if p!=patched and not p.is_relative_to(libs/'net/minecraft/server')]
    with tempfile.TemporaryDirectory(prefix='tlc-presence-compile-') as name:
        work=Path(name);out=work/'classes';out.mkdir();nested=work/'nested';nested.mkdir();home=work/'home';home.mkdir();temp=work/'tmp';temp.mkdir()
        with zipfile.ZipFile(sable) as z:
            member='META-INF/jarjar/sable-companion-common-1.21.1-1.6.0.jar';info=z.getinfo(member);need(0<info.file_size<=131072)
            companion=nested/'sable-companion.jar';companion.write_bytes(z.read(info))
        cp=os.pathsep.join(map(str,[patched,srg,*others,*sorted((runtime/'mods').glob('*.jar')),companion]))
        env={'HOME':str(home),'TMPDIR':str(temp),'PATH':str(jdk/'bin')+':/usr/bin:/bin','JAVA_HOME':str(jdk),'LANG':'C.UTF-8'}
        javac=[str(jdk/'bin/javac')] if (jdk/'bin/javac').is_file() else [str(java),'-m','jdk.compiler/com.sun.tools.javac.Main']
        ver=subprocess.check_output([*javac,'-version'],stderr=subprocess.STDOUT,env=env,timeout=10);need(re.fullmatch(rb'javac 21(?:[.0-9]+)?\n',ver) is not None)
        args=['--release','21'] if (jdk/'lib/ct.sym').is_file() else ['-source','21','-target','21']
        subprocess.run([*javac,'-proc:none',*args,'-cp',cp,'-d',str(out),*map(str,files)],check=True,env=env,timeout=120)
        roster={p.relative_to(out).as_posix() for p in out.rglob('*.class')};need(roster==EXPECTED)
        subprocess.run([str(java),'-cp',str(out),'fr.tlc.expedition.core.CrewDeckPresenceTest'],check=True,env=env,timeout=30)
        need(before=={str(p):sha(p) for p in files} and all(sha(p)==spec[n]['sha256'] for n,p in actual.items()))
        print(f'TLC_CREW_SABLE_PRESENCE_COMPILE_PASS classes={len(roster)} exact_core_files=105 activation=0 player=0 runtime=0 mode={"release21" if args[0]=="--release" else "source_target21"}',flush=True)
if __name__=='__main__':main()
