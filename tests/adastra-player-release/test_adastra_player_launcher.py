import ast,base64,hashlib,importlib.util,io,json,os,re,selectors,signal,subprocess,tempfile,time,unittest,zipfile
from unittest.mock import patch
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];B=ROOT/"lab/playable/adastra-stock"
spec=importlib.util.spec_from_file_location("adastra_launcher",B/"adastra-launch.py");m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Tests(unittest.TestCase):
 def test_hardblocks(self):
  self.assertFalse(m.SOURCE_READY);self.assertFalse(m.DOCKER_PATH_QUALIFIED);self.assertEqual(m.QUALIFICATION_SHA256,"UNSEALED")
  for player in (True,False):
   with self.assertRaises(m.Refused):m.source_guard(player)
 def test_profile(self):
  a=m.inputs();self.assertEqual(len(a["world"]),40);self.assertEqual(len(a["runtime"]["libraries_sha256"]),102)
  self.assertEqual(len(m.CORE),4);self.assertEqual(m.PORT,25582)
  raw=base64.b64decode((B/"tlc-ad-astra-stock.mrpack.base64").read_bytes().strip(),validate=True)
  self.assertEqual(hashlib.sha256(raw).hexdigest(),m.CORE_PACK)
  with zipfile.ZipFile(io.BytesIO(raw)) as z:
   self.assertEqual(z.namelist(),["modrinth.index.json"]);self.assertIsNone(z.testzip());p=json.loads(z.read("modrinth.index.json"))
  self.assertEqual(p["dependencies"],{"minecraft":"1.21.1","neoforge":"21.1.268"})
  self.assertEqual({x["path"][5:]for x in p["files"]},set(m.CORE));self.assertTrue(all(x["env"]=={"client":"required","server":"required"}for x in p["files"]))
 def test_no_qa_launch(self):
  for mode in ("player","smoke"):
   args=m.java_args("a"*32,mode)
   self.assertEqual(args,["-Xms1G","-Xmx3G","@libraries/net/neoforged/neoforge/21.1.268/unix_args.txt","nogui"])
  self.assertEqual(m.props("smoke")["server-port"],"0");self.assertEqual(m.props("smoke")["server-ip"],"127.0.0.1")
  self.assertTrue(m.root_path("a"*32).endswith("a"*32))
 def test_source_controls(self):
  s=(B/"adastra-launch.py").read_text()
  self.assertNotRegex(s,r'HOST_JAR_SHA256|tlc-adastra-stock-seed.jar|Dtlc.playerlab')
  self.assertIn("run([\"docker\",\"rm\",oldid]) # deliberately NO -v",s)
  self.assertIn("stock_readback(m)",s)
  self.assertIn('test "$count" = 4',s)
 def test_parser(self):
  g=m.gate();self.assertEqual(g.family("entities/r.0.0.mca",False),"entities")
  with self.assertRaises(g.Refusal):g.family("mods/qa.jar",False)
 def test_owned_smoke_cleanup(self):
  nonce="a"*32;cid="b"*64
  base={"State":{"Running":False,"Pid":0},"Config":{"Labels":{"com.tlc.mode":"smoke"}}}
  with patch.multiple(m,OWNED_SMOKE_NONCE=nonce,OWNED_SMOKE_CID=cid,DOCKER_ENDPOINT="unix:///var/run/docker.sock"), patch.object(m,"inspect_owned",return_value=base) as ins, patch.object(m,"attached") as att, patch.object(m,"volume",side_effect=[True,False]), patch.object(m,"run") as run:
   m.cleanup_failed_smoke()
   self.assertEqual(ins.call_count,2);self.assertEqual(att.call_args_list[0].args,(nonce,cid));self.assertEqual(att.call_args_list[1].args,(nonce,))
   self.assertEqual([x.args[0] for x in run.call_args_list],[["docker","rm",cid],["docker","volume","rm",m.volume_name(nonce)]])
   self.assertIsNone(m.OWNED_SMOKE_CID);self.assertIsNone(m.OWNED_SMOKE_NONCE)
 def test_ambiguous_cleanup_refuses(self):
  nonce="a"*32;cid="b"*64
  for base in ({"State":{"Running":False,"Pid":0},"Config":{"Labels":{"com.tlc.mode":"player"}}},{"State":{"Running":False,"Pid":123},"Config":{"Labels":{"com.tlc.mode":"smoke"}}}):
   with patch.multiple(m,OWNED_SMOKE_NONCE=nonce,OWNED_SMOKE_CID=cid,DOCKER_ENDPOINT="unix:///var/run/docker.sock"), patch.object(m,"inspect_owned",return_value=base), patch.object(m,"attached"), patch.object(m,"run") as run:
    with self.assertRaises(m.Refused):m.cleanup_failed_smoke()
    run.assert_not_called()
  with patch.multiple(m,OWNED_SMOKE_NONCE=nonce,OWNED_SMOKE_CID=None,DOCKER_ENDPOINT="unix:///var/run/docker.sock"),patch.object(m,"attached",side_effect=m.Refused("foreign attachment")),patch.object(m,"run") as run:
   with self.assertRaises(m.Refused):m.cleanup_failed_smoke()
   run.assert_not_called()
 def test_closed_log_order_preserved(self):
  nonce="c"*32;cid="d"*64
  base={"State":{"Running":False,"Restarting":False,"Dead":False,"OOMKilled":False,"Pid":0,"ExitCode":0},"Config":{"Labels":{"com.tlc.nonce":nonce}}}
  class R:
   stderr=""
  for lines,ok,stage,witness in (
   ("All dimensions are saved\nStopping server\nAll dimensions are saved\n",True,"closed_attachment",(1,2,1)),
   ("All dimensions are saved\nStopping server\n",False,"closed_log_save",(1,1,0)),
   ("Stopping server\nAll dimensions are saved\nAll dimensions are saved\n",False,"closed_log_save",(1,2,2)),
   ("Stopping server\nStopping server\nAll dimensions are saved\n",False,"closed_log_stop",(2,1,0)),
   ("All dimensions are saved\n",False,"closed_log_stop",(0,1,0))):
   r=R();r.stdout=lines
   with patch.multiple(m,STOP_WITNESS=None,STAGE="guard"),patch.object(m,"inspect_owned",return_value=base),patch.object(m,"run",return_value=r),patch.object(m,"attached") as attached:
    if ok:m.check_closed(cid);attached.assert_called_once_with(nonce,cid)
    else:
     with self.assertRaises(m.Refused):m.check_closed(cid)
     attached.assert_not_called()
    self.assertEqual((m.STAGE,m.STOP_WITNESS),(stage,witness))
 def test_stock_fifo_contract(self):
  nonce="a"*32;cid="b"*64
  for mode in ("smoke","player"):
   args=m.runtime_args(nonce,mode)
   self.assertEqual(args[0],"-c");self.assertEqual(args[2],"tlc-stock-console");self.assertEqual(args[3:],m.java_args(nonce,mode))
   self.assertIn("exec 3<>",args[1]);self.assertIn('exec java "$@" <&3',args[1]);self.assertIn("mkfifo -m 600",args[1])
   self.assertEqual(m.props(mode)["enable-rcon"],"false")
  base={"State":{"Running":True},"Config":{"Labels":{"com.tlc.nonce":nonce}}}
  class R:stdout="";stderr=""
  with patch.object(m,"inspect_owned",return_value=base),patch.object(m,"run",return_value=R()) as run:
   for commands in (["stop"],m.stock_commands()[0]):
    m.console_send(cid,commands)
    args=run.call_args.args[0]
    self.assertEqual(args[:9],["docker","exec","--user","1000:1000",cid,"/usr/bin/timeout","10s","/bin/bash","-c"])
    self.assertIn('printf',args[9]);self.assertIn('"$@"',args[9]);self.assertEqual(args[11:],commands)
    self.assertEqual(run.call_args.kwargs["timeout"],20)
   with self.assertRaises(m.Refused):m.console_send(cid,["stop; say fake"])
   with self.assertRaises(m.Refused):m.console_send(cid,["list"])
   self.assertEqual(run.call_count,2)
  with self.assertRaises(m.Refused):m.console_path("../x")
 @unittest.skipUnless(os.name=="posix","POSIX FIFO test only")
 def test_benign_fifo_separate_writers(self):
  # Actual shell FIFO with cat only, no Docker/game, and test-local path/UID.
  nonce="d"*32
  with tempfile.TemporaryDirectory() as td:
   path=td+"/fifo"
   script=m.runtime_args(nonce,"smoke")[1].replace(m.console_path(nonce),path).replace("1000:1000:600",f"{os.getuid()}:{os.getgid()}:600").replace('exec java "$@"','exec /bin/cat')
   p=subprocess.Popen(["/bin/bash","-c",script],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,start_new_session=True)
   try:
    with selectors.DefaultSelector() as sel:
     sel.register(p.stdout,selectors.EVENT_READ)
     for word in ("first","second"):
      until=time.monotonic()+3
      while not os.path.exists(path) and time.monotonic()<until:time.sleep(.01)
      self.assertTrue(os.path.exists(path))
      cmd=f"""set -eu; test -p '{path}'; printf '%s\\n' "$@" > '{path}'"""
      subprocess.run(["/usr/bin/timeout","2s","/bin/bash","-c",cmd,"test",word],check=True)
      self.assertTrue(sel.select(2));self.assertEqual(p.stdout.readline(),(word+"\n").encode())
      self.assertIsNone(p.poll())
   finally:
    if p.poll() is None:os.killpg(p.pid,signal.SIGTERM)
    p.wait(timeout=3)
    p.stdout.close()
 def test_stock_console_native_markers(self):
  cid="e"*64;commands,markers=m.stock_commands()
  head="There are 0 of a max of 1 players online\nSaved the game\n"
  lines=["[Server thread/INFO] [minecraft/MinecraftServer]: "+("[Not Secure] " if i%2 else "")+"[Server] "+x+"\n" for i,x in enumerate(markers)]
  class R:stderr=""
  for raw,ok in ((head+"".join(lines),True),(head+"".join(lines[:-1]),False),(head+"".join(lines+[lines[0]]),False)):
   r=R();r.stdout=raw
   with patch.object(m,"console_send") as send,patch.object(m,"inspect_owned",return_value={"State":{"Running":True}}),patch.object(m,"run",return_value=r),patch.object(m.time,"monotonic",side_effect=[0,0,61]),patch.object(m.time,"sleep"):
    if ok:m.smoke_console(cid)
    else:
     with self.assertRaises(m.Refused):m.smoke_console(cid)
    send.assert_called_once_with(cid,commands)
 @unittest.skipUnless(os.name=="posix","GNU shell collation test only")
 def test_exact_stock_inventory_c_locale(self):
  names=["entities/r.-1.-1.mca","entities/r.-1.0.mca","entities/r.0.-1.mca","entities/r.0.0.mca"]
  script=m.stock_inventory_body(m.root_path("e"*32),names)
  self.assertIn("LC_ALL=C sort",script)
  # Reproduce the exact comparison with stdin in place of find on a world.
  body=script.replace("cd "+m.root_path("e"*32)+"/"+m.WORLD+"\n","").replace("find . -type f -path '*/entities/*' -print","cat")
  for rows,ok in ((names[::-1],True),(names[:-1],False),(names+["entities/r.1.1.mca"],False),(names+["DIM1/entities/r.0.0.mca"],False)):
   raw="\n".join("./"+x for x in rows)+"\n"
   p=subprocess.run(["/bin/bash","-c",body],input=raw,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env={**os.environ,"LC_ALL":"C.UTF-8"},timeout=5)
   self.assertEqual(p.returncode==0,ok)
  with self.assertRaises(m.Refused):m.stock_inventory_body(m.root_path("e"*32),names[:-1])
if __name__=="__main__":unittest.main()
