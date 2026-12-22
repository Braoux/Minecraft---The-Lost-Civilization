"""Run #103 on Minecraft Java 1.21.1; console test invokes approved fixture endpoints."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import queue
import subprocess
import threading
import time
class Server:
 def __init__(self,path,jar):self.path,self.jar=Path(path),jar
 def __enter__(self):
  self.proc=subprocess.Popen(['java','-Xms640M','-Xmx1500M','-jar',str(self.jar),'nogui'],cwd=self.path,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
  self.lines=queue.Queue()
  def drain():
   with (self.path/'private-run.log').open('w') as log:
    for s in self.proc.stdout:
     log.write(s);log.flush();self.lines.put(s)
  self.thread=threading.Thread(target=drain,daemon=True);self.thread.start()
  try:self.expect('Done (',120)
  except Exception:self.close();raise
  return self
 def expect(self,needle,seconds=15):
  until=time.monotonic()+seconds
  while time.monotonic()<until:
   if self.proc.poll() is not None and self.lines.empty():raise RuntimeError('Minecraft exited')
   try:s=self.lines.get(timeout=0.25)
   except queue.Empty:continue
   if needle in s:return s
  raise RuntimeError('Timed out: '+needle)
 def command(self,c):
  self.proc.stdin.write(c+'\n');self.proc.stdin.flush()
 def close(self):
  if self.proc.poll() is None:
   try:self.command('stop');self.proc.wait(timeout=45)
   except (subprocess.TimeoutExpired,BrokenPipeError):
    self.proc.terminate()
    try:self.proc.wait(timeout=10)
    except subprocess.TimeoutExpired:self.proc.kill();self.proc.wait(timeout=10)
 def __exit__(self,kind,*_):
  self.close()
  if kind is None and self.proc.returncode:raise RuntimeError('Minecraft stopped abnormally')

def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--server-jar',type=Path,required=True,help='Official Minecraft Java 1.21.1 server JAR')
 parser.add_argument('--eula-accepted',action='store_true',help='Confirm you accept the Minecraft EULA for this disposable test')
 args=parser.parse_args()
 if not args.eula_accepted: parser.error('This test requires explicit Minecraft EULA acceptance')
 jar=args.server_jar.resolve(strict=True)
 if jar.stat().st_size!=51627615 or hashlib.sha1(jar.read_bytes()).hexdigest()!="59353fb40c36d304f2035d51e7d6e6baa98dc05c":
  parser.error('Expected the official Minecraft Java 1.21.1 server file')
 src=Path(__file__).resolve().parents[1]/'campaign/recap-fixture'
 snapshot=hashlib.sha256()
 for f in sorted(src.rglob('*')):
  if f.is_symlink(): parser.error('Unexpected symlink in the legacy reader pack')
  if f.is_file():snapshot.update(f.relative_to(src).as_posix().encode()+b"\0"+hashlib.sha256(f.read_bytes()).digest())
 if snapshot.hexdigest()!="e91787b445c790e457ad6b9135781951270ba0eeb5840217532ba11259539b84":
  parser.error('The legacy reader pack changed; review the proof before running it')
 with tempfile.TemporaryDirectory(prefix='tlc-recap-proof-') as tmp:
  run(Path(tmp),jar,src)

def run(p,jar,src):
 (p/'eula.txt').write_text('eula=true\n')
 (p/'server.properties').write_text('server-ip=127.0.0.1\nserver-port=0\nonline-mode=true\nwhite-list=true\nenforce-whitelist=true\nenable-rcon=false\nlevel-name=World\nview-distance=3\nsimulation-distance=3\nlevel-seed=15103\n')
 dp=p/'World/datapacks'
 dp.mkdir(parents=True)
 shutil.copytree(src,dp/'tlc_recap_fixture')
 ov=dp/'tlc_recap_proof'
 fn=ov/'data/tlc_recap_proof/function'
 fn.mkdir(parents=True)
 (ov/'pack.mcmeta').write_text(json.dumps({'pack':{'pack_format':48,'description':'Isolated test fixture; no campaign data'}}))
 world='tlc_recap_fixture:world'
 coords={'a':(5,290,5,'iron_block'),'b':(6,290,5,'gold_block')}
 for key,(x,y,z,material) in coords.items():
  (fn/f'publish_{key}.mcfunction').write_text(
   f'execute unless dimension minecraft:overworld run return 0\n'
   f'execute unless loaded {x} {y} {z} run return 0\n'
   f'execute unless block {x} {y} {z} minecraft:{material} run return 0\n'
   f'execute if data storage {world} facts unless data storage {world} facts{{schema:1b}} run return 0\n'
   f'execute if data storage {world} facts{{schema:1b,{key}:1b}} run return 0\n'
   f'execute unless data storage {world} facts run data modify storage {world} facts set value {{schema:1b}}\n'
   f'data modify storage {world} facts.{key} set value 1b\n'
   'return 1\n')
 def cmd(s,c,k,timeout=8):
  s.command(c)
  return s.expect(k,timeout)
 def ready(s):
  cmd(s,'datapack list enabled','tlc_recap_proof')
  cmd(s,'list','There are 0 of a max')
  cmd(s,'forceload add 5 5','force loaded')
  for i in range(10):
   try:cmd(s,'execute if loaded 5 290 5 run say READY!','READY!',2);break
   except RuntimeError:pass
  else:raise RuntimeError('fixture chunk unavailable')
 def expect(s,clauses,label):
  cmd(s,'execute '+clauses+' run say CHECK_'+label+'!','CHECK_'+label+'!')
 def publish(s,key,result):
  cmd(s,f'function tlc_recap_proof:publish_{key}',f'publish_{key} returned {result}')
 def block(s,key):
  x,y,z,what=coords[key]
  cmd(s,f'setblock {x} {y} {z} minecraft:'+what,'Changed the block')
 def test_save(s):
  cmd(s,'forceload remove all','force loaded')
  cmd(s,'save-all flush','Saved the game',30)
 with Server(p,jar) as s:
  ready(s)
  expect(s,f'unless data storage {world} facts','EMPTY')
  publish(s,'a',0);publish(s,'b',0)
  expect(s,f'unless data storage {world} facts','UNVERIFIED')
  block(s,'a');block(s,'b')
  expect(s,f'unless data storage {world} facts','NO_OPT_IN')
  publish(s,'b',1)
  expect(s,f'if data storage {world} facts{{schema:1b,b:1b}} unless data storage {world} facts.a','B_FIRST_NO_A')
  publish(s,'b',0)
  publish(s,'a',1)
  expect(s,f'if data storage {world} facts{{schema:1b,a:1b,b:1b}}','BOTH')
  publish(s,'a',0)
  test_save(s)
 with Server(p,jar) as s:
  ready(s)
  expect(s,f'if data storage {world} facts{{schema:1b,a:1b,b:1b}}','DURABLE_WITH_RESTART')
  publish(s,'b',0);publish(s,'a',0)
  # Future schema must fail closed rather than be rewritten by an older fixture.
  cmd(s,f'data modify storage {world} facts set value {{schema:2b}}','Modified storage')
  publish(s,'a',0);publish(s,'b',0)
  expect(s,f'if data storage {world} facts{{schema:2b}} unless data storage {world} facts.a unless data storage {world} facts.b','VERSION_UNCHANGED')
  test_save(s)
 print('PASS: two real Vanilla 1.21.1 starts; 7 state checkpoints; 10 publication calls; no players',flush=True)
 print('Fixture functions and operator console only. No UI, client, actor consent, auth, or multiplayer claim.',flush=True)
if __name__=='__main__':main()
