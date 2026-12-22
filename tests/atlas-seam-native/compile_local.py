"""Compile reviewed synthetic Java against a trusted official installed server; no downloads."""
import argparse,hashlib,io,pathlib,subprocess,zipfile
B=pathlib.Path(__file__).resolve().parent

def need(ok):
 if not ok:raise RuntimeError('invalid compile preflight')

def main():
 p=argparse.ArgumentParser();p.add_argument('--installed',type=pathlib.Path,required=True);p.add_argument('--output',type=pathlib.Path,required=True);a=p.parse_args();root=a.installed.resolve();out=a.output.absolute();need(not out.exists() and not out.is_symlink());out.mkdir(mode=0o700)
 argfile=root/'libraries/net/neoforged/neoforge/21.1.268/unix_args.txt';lines=argfile.read_text().splitlines();module=next(l[3:] for l in lines if l.startswith('-p '));legacy=next(l.split('=',1)[1] for l in lines if l.startswith('-DlegacyClassPath='));fixed=['libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar','libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-universal.jar','libraries/net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar']
 refs=[root/v for v in fixed+(module+':'+legacy).split(':')];need(all(x.is_file() and x.resolve().is_relative_to(root) for x in refs));cp=':'.join(str(x) for x in refs)
 subprocess.run(['java','-m','jdk.compiler/com.sun.tools.javac.Main','-proc:none','-source','21','-target','21','-classpath',cp,'-d',str(out),str(B/'src/fr/tlc/proof/AtlasSeamRuntimeProof.java')],check=True)
 classes=sorted(out.rglob('*.class'));need(classes and all(x.resolve().is_relative_to(out.resolve()) for x in classes));b=io.BytesIO()
 with zipfile.ZipFile(b,'w',compression=zipfile.ZIP_DEFLATED) as z:
  for f in classes:z.writestr(zipfile.ZipInfo(str(f.relative_to(out)),(1980,1,1,0,0,0)),f.read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
  z.writestr(zipfile.ZipInfo('META-INF/neoforge.mods.toml',(1980,1,1,0,0,0)),(B/'resources/META-INF/neoforge.mods.toml').read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
 print(hashlib.sha256(b.getvalue()).hexdigest())
if __name__=='__main__':main()
