"""Read-only mocked Docker integration with exact delivered launcher bytes.
No Docker, user config, world, player, network or filesystem writes.
"""
import argparse,copy,importlib.util,json,subprocess,sys,types,unittest,zipfile
from pathlib import Path
PROBE=None;RAW=None;CID="a"*64;ENDPOINT="npipe:////./pipe/dockerDesktopLinuxEngine"
DATA={"names":["Synthetic"],"rcon":"0"*48}
PROPS="online-mode=true\nwhite-list=true\nenforce-whitelist=true\nenforce-secure-profile=true\nenable-rcon=true\nlevel-name=world\nserver-port=25565\nrcon.port=25575\n"
def source():
    m=types.ModuleType("exact_test_alpha");m.__file__="/not-executed/alpha-launch.py";exec(compile(RAW,"alpha-launch.py","exec"),m.__dict__);m.os=types.SimpleNamespace(name="nt",environ={});return m
def fixture(L):
    cfg={"Volumes":{"/data":{}},"Entrypoint":["entry"],"Cmd":["run"]}
    x={"Id":CID,"Name":"/"+L.NAME,"Config":{"Labels":{"com.tlc.project":L.PROJECT},"Image":L.IMAGE,
      "Entrypoint":cfg["Entrypoint"],"Cmd":cfg["Cmd"],"Healthcheck":{"Test":["NONE"]},
      "Env":[k+"="+v for k,v in L.environment(DATA).items()]},
      "HostConfig":{"NetworkMode":L.NETWORK,"Privileged":False,"PidMode":"","CapDrop":["ALL"],
      "CapAdd":["CHOWN","DAC_OVERRIDE","FOWNER","SETUID","SETGID"],"SecurityOpt":["no-new-privileges"],
      "RestartPolicy":{"Name":"no"},"LogConfig":{"Type":"json-file","Config":{"max-size":"8m","max-file":"1"}},
      "PortBindings":copy.deepcopy(PROBE.PORTS),"PublishAllPorts":False},
      "Mounts":[{"Destination":"/data","Type":"volume","Name":L.VOLUME,"RW":True},
      {"Destination":"/pack/tlc-alpha-core.mrpack","Type":"bind","RW":False}],
      "State":{"Running":True,"StartedAt":"2026-12-24T12:00:00Z"},"RestartCount":0,
      "NetworkSettings":{"Ports":copy.deepcopy(PROBE.PORTS)}}
    return cfg,x
class Fake:
    def __init__(self,L):
        self.L=L;self.cfg,self.x=fixture(L);self.props=PROPS;self.ops=[]
        self.names=[{"name":"Synthetic","uuid":"12345678-1234-1234-1234-123456789abc"}];self.list="There are 1 of a max of 4 players online: Synthetic"
        self.endpoint=ENDPOINT;self.context_second=None;self.change_epoch=False;self.inspections=0;self.commands=[]
    def __call__(self,a,timeout):
        self.commands.append(a[:])
        if a==["docker","context","inspect","--format","{{json .Endpoints.docker.Host}}"]:
            val=json.dumps(self.context_second if self.context_second is not None and len(self.commands)>1 else self.endpoint)
        else:
            assert a[:3]==["docker","--host",ENDPOINT];v=a[3:]
            if v[:1]==["version"]:val="28.0.0"
            elif v[:1]==["info"]:val="linux"
            elif v[:2]==["image","inspect"]:val=json.dumps([{"Config":self.cfg,"RepoDigests":["itzg/minecraft-server@"+self.L.IMAGE.split("@",1)[1]]}])
            elif v[:2]==["volume","inspect"]:val=json.dumps([{"Name":self.L.VOLUME,"Driver":"local","Options":{},"Labels":{"com.tlc.project":self.L.PROJECT}}])
            elif v[:1]==["ps"]:val=CID
            elif v==["inspect",CID]:
                self.inspections+=1
                x=copy.deepcopy(self.x)
                if self.change_epoch and self.inspections>1:x["State"]["StartedAt"]="2026-12-24T13:00:00Z"
                val=json.dumps([x])
            elif v[:4]==["exec",CID,"/bin/bash","-c"]:
                assert PROBE.sha(v[4].encode())==PROBE.CHECK_SCRIPT_SHA;val="synthetic exact guard"
            elif v==["exec",CID,"cat","/data/whitelist.json"]:val=json.dumps(self.names)
            elif v==["exec",CID,"cat","/data/ops.json"]:val=json.dumps(self.ops)
            elif v==["exec",CID,"cat","/data/server.properties"]:val=self.props
            elif v==["exec",CID,"rcon-cli","list"]:val=self.list
            else:raise AssertionError("unexpected command")
        return subprocess.CompletedProcess(a,0,val,"")
class Tests(unittest.TestCase):
    def checked(self,edit=None):
        L=source();fake=Fake(L);r=PROBE.ReadOnly(Path("/not-executed"));r.capture=fake
        if edit:edit(fake)
        return PROBE.verify_live(L,r,DATA),fake
    def test_exact_origin_positive(self):
        count,fake=self.checked();self.assertEqual(count,1)
        self.assertTrue(any("rcon-cli" in a for a in fake.commands))
        self.assertFalse(any(any(x in ("pull","start","stop","rm","run","create") for x in a) for a in fake.commands))
    def bad(self,edit):
        with self.assertRaises(Exception) as caught:self.checked(edit)
        self.assertIn(type(caught.exception).__name__,("Refused",))
    def test_profile_false(self):self.bad(lambda f:setattr(f,"props",PROPS.replace("enforce-secure-profile=true","enforce-secure-profile=false")))
    def test_duplicate(self):self.bad(lambda f:setattr(f,"props",PROPS+"enforce-secure-profile=true\n"))
    def test_continuation(self):self.bad(lambda f:setattr(f,"props",PROPS+"motd=continued\\\n"))
    def test_ops(self):self.bad(lambda f:setattr(f,"ops",[{"name":"Synthetic"}]))
    def test_whitelist(self):self.bad(lambda f:setattr(f,"names",[]))
    def test_rcon_public(self):self.bad(lambda f:f.x["NetworkSettings"]["Ports"].update({"25575/tcp":[{"HostIp":"127.0.0.1","HostPort":"25575"}]}))
    def test_wildcard(self):self.bad(lambda f:f.x["HostConfig"]["PortBindings"]["25565/tcp"][0].update(HostIp="0.0.0.0"))
    def test_zero_player(self):self.bad(lambda f:setattr(f,"list","There are 0 of a max of 4 players online: "))
    def test_wrong_player(self):self.bad(lambda f:setattr(f,"list","There are 1 of a max of 4 players online: Other"))
    def test_upstream_frame_lf(self):
        count,_=self.checked(lambda f:setattr(f,"list","There are 1 of a max of 4 players online: Synthetic\n\x1b[0m\n"));self.assertEqual(count,1)
    def test_upstream_frame_crlf(self):
        count,_=self.checked(lambda f:setattr(f,"list","There are 1 of a max of 4 players online: Synthetic\r\n\x1b[0m\r\n"));self.assertEqual(count,1)
    def test_plain_final_newline(self):
        count,_=self.checked(lambda f:setattr(f,"list","There are 1 of a max of 4 players online: Synthetic\n"));self.assertEqual(count,1)
    def test_framed_multi_roster(self):
        self.assertEqual(PROBE.list_witness("There are 2 of a max of 4 players online: Synthetic, Other\n\x1b[0m\n",["Synthetic","Other"]),2)
    def test_frame_refuses_extra_or_arbitrary(self):
        base="There are 1 of a max of 4 players online: Synthetic"
        for raw in ("Using config file: /root/.rcon-cli.env\n"+base+"\n\x1b[0m\n",
                    "\n"+base+"\n\x1b[0m\n",base+"\n\x1b[31m\n",base+"\x1b[0m\n",
                    base+"\n\x1b[0m\n\x1b[0m\n",base+"\n\x1b[0m\nextra",
                    base+"\n\x1b[0m\n\x00",base+"\t\n\x1b[0m\n",base+"\n\n\x1b[0m\n",
                    base+"\r\n\x1b[0m\n\n",base+"\n\n",base+"\n\x1b[0m"):
            with self.subTest(raw=raw):self.bad(lambda f:setattr(f,"list",raw))
    def test_frame_preserves_count_and_roster(self):
        for raw in ("There are 0 of a max of 4 players online: \n\x1b[0m\n",
                    "There are 1 of a max of 4 players online: Other\n\x1b[0m\n",
                    "There are 2 of a max of 4 players online: Synthetic\n\x1b[0m\n",
                    "There are 1 of a max of 4 players online: Synthetic, Other\n\x1b[0m\n",
                    "There are 1 of a max of 5 players online: Synthetic\n\x1b[0m\n"):
            with self.subTest(raw=raw):self.bad(lambda f:setattr(f,"list",raw))
        with self.assertRaises(PROBE.Refused):
            PROBE.list_witness("There are 2 of a max of 4 players online: Synthetic, synthetic\n\x1b[0m\n",["Synthetic","Other"])
    def test_epoch(self):self.bad(lambda f:setattr(f,"change_epoch",True))
    def test_remote_endpoint(self):self.bad(lambda f:setattr(f,"endpoint","tcp://remote:2375"))
    def test_context_switch(self):self.bad(lambda f:setattr(f,"context_second","npipe:////./pipe/other"))
    def test_mutation_denied(self):
        r=PROBE.ReadOnly(Path("/not-executed"));r.endpoint=ENDPOINT
        for c in ("start","stop","pull","run","rm","create"):
            with self.assertRaises(PROBE.Refused):r.allowed(["docker",c,CID])
    def test_arbitrary_exec_denied(self):
        r=PROBE.ReadOnly(Path("/not-executed"));r.endpoint=ENDPOINT;r.cid=CID
        with self.assertRaises(PROBE.Refused):r.allowed(["docker","exec",CID,"/bin/bash","-c","rm -rf /data"])
def main():
    global RAW,PROBE
    p=argparse.ArgumentParser();p.add_argument("--alpha-zip",type=Path,required=True);a=p.parse_args()
    path=Path(__file__).resolve().with_name("Verifier-Playit.py")
    spec=importlib.util.spec_from_file_location("probe",path);PROBE=importlib.util.module_from_spec(spec);spec.loader.exec_module(PROBE)
    with zipfile.ZipFile(a.alpha_zip) as z:RAW=z.read("alpha-launch.py")
    if PROBE.sha(RAW)!=PROBE.LAUNCH_SHA:raise SystemExit(2)
    result=unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests));raise SystemExit(not result.wasSuccessful())
if __name__=="__main__":main()
