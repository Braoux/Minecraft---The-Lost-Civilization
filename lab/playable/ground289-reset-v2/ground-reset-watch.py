#!/usr/bin/env python3
"""Opt-in foreground one-reset watcher for Ground vNext. Inert until final exact release is independently sealed.
No daemon, no host service, no network/permissions changes. Old volume is retained.
"""
import argparse,contextlib,hashlib,importlib.util,json,os,re,secrets,stat,sys,tempfile,time
from dataclasses import dataclass
from pathlib import Path
LAUNCHER_SHA='UNSEALED'  # Final external reviewed V2 launcher only.
LIMIT_SECONDS=6*60*60
POLL_SECONDS=3
PROJECT='tlc-playlab-ground-289-v2'
LOCAL_CONFIG='TLC-Ground-289-v2'
class Hold(RuntimeError):pass
def need(v):
    if not v:raise Hold('reset held')
def sha(b):return hashlib.sha256(b).hexdigest()
@dataclass(frozen=True)
class Observation:
    cid:str;nonce:str;started:str;engine:str;volume:str;config:tuple;running:bool
    def binding(self):return (self.cid,self.nonce,self.started,self.engine,self.volume,self.config)
def same(a,b):return a.binding()==b.binding()
class Supervisor:
    """One reset per explicit foreground opt-in; backend is serialized under project lock."""
    def __init__(self,backend,clock=time.monotonic,sleep=time.sleep):self.b=backend;self.clock=clock;self.sleep=sleep
    def run(self):
        deadline=self.clock()+LIMIT_SECONDS
        with self.b.lock():
            previous=self.b.observe();need(previous.running);self.b.initial(previous)
        while self.clock()<deadline:
            self.sleep(min(POLL_SECONDS,max(0,deadline-self.clock())))
            need(self.clock()<deadline)
            with self.b.lock():
                current=self.b.observe();need(same(previous,current))
                if current.running:continue
                if not self.b.closed_request(previous):return 'normal_stop'
                # Explicit current request and exact clean stop are the only
                # authority for a new generation. Backend rechecks immediately
                # before each irreversible-to-container (not world) transition.
                need(self.clock()<deadline)
                self.b.fresh(previous,deadline)
                return 'reset_ready'
        return 'expired'
class DockerBackend:
    def __init__(self,g,path):
        self.g=g;self.launch=path;self.g.local_engine(False)
        self.endpoint=g.DOCKER_ENDPOINT;need(self.endpoint in ('npipe:////./pipe/dockerDesktopLinuxEngine','npipe:////./pipe/docker_engine'))
        self.local=Path(os.environ['LOCALAPPDATA']).resolve()/LOCAL_CONFIG
        need(self.local.resolve()==self.local and self.local.is_dir() and not self.local.is_symlink() and not getattr(self.local.lstat(),'st_file_attributes',0)&0x400)
        self.config_path=self.local/'identities.json';self.pin=None
    def lock(self):return self.g.project_lock(False)
    def config(self):
        p=self.config_path;need(p.resolve()==p and p.is_file() and not p.is_symlink());pre=p.lstat()
        need(stat.S_ISREG(pre.st_mode) and pre.st_nlink==1 and not getattr(pre,'st_file_attributes',0)&0x400)
        raw=self.g.regular(p,4096);post=p.lstat();finger=lambda x:(x.st_dev,x.st_ino,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
        need(finger(pre)==finger(post));entries=json.loads(raw);need(type(entries) is list and 1<=len(entries)<=4)
        import uuid
        for x in entries:need(type(x) is dict and set(x)=={'uuid','name'} and str(uuid.UUID(x['uuid']))==x['uuid'] and uuid.UUID(x['uuid']).int!=0)
        self.g.names(','.join(x['name'] for x in entries));need(len({x['uuid'] for x in entries})==len(entries))
        return (finger(post),sha(raw)),entries
    def local_scope(self):
        need(not os.environ.get('DOCKER_HOST') and not os.environ.get('DOCKER_CONTEXT') and self.g.DOCKER_ENDPOINT==self.endpoint and Path(os.environ['LOCALAPPDATA']).resolve()/LOCAL_CONFIG==self.local)
        need(sha(self.g.regular(self.launch,128<<10))==LAUNCHER_SHA)
        row=self.g.run(['docker','info','--format','{{.ID}}'],timeout=15).stdout.strip()
        need(re.fullmatch(r'[A-Za-z0-9:-]{8,256}',row));return row
    def local_image(self):
        rows=json.loads(self.g.run(['docker','image','inspect',self.g.IMAGE],timeout=20).stdout)
        self.g.validate_image_config(rows);self.g.IMAGE_VALIDATED=True
    def volume_fingerprint(self,nonce):
        g=self.g;need(g.volume(nonce));v=json.loads(g.run(['docker','volume','inspect',g.volume_name(nonce)],timeout=20).stdout)
        need(type(v) is list and len(v)==1 and v[0]['Name']==g.volume_name(nonce) and v[0]['Driver']=='local' and isinstance(v[0].get('CreatedAt'),str) and v[0]['CreatedAt'])
        return sha(json.dumps({k:v[0].get(k) for k in ('Name','Driver','Scope','CreatedAt','Labels','Mountpoint','Options')},sort_keys=True).encode())
    def observe(self):
        g=self.g;engine=self.local_scope();config,_=self.config(); x=g.container();need(type(x) is dict)
        cid=x['Id'];labels=x['Config']['Labels'];nonce=labels['com.tlc.nonce'];need(labels['com.tlc.mode']=='player')
        g.inspect_owned(cid,nonce);g.attached(nonce,cid);volume=self.volume_fingerprint(nonce)
        st=x['State'];started=st['StartedAt'];need(type(started) is str and started and x.get('RestartCount')==0 and not st.get('Restarting') and not st.get('Dead') and not st.get('OOMKilled'))
        running=st['Running'];need(type(running) is bool and type(st.get('Pid')) is int and (st['Pid']>0 if running else st['Pid']==0 and st['ExitCode']==0))
        return Observation(cid,nonce,started,engine,volume,config,running)
    def initial(self,previous):
        g=self.g;need(previous.running);self.local_image();m=g.source_guard(True);config,entries=self.config();need(config==previous.config)
        m['nonce']=previous.nonce;g.verify_root(m,entries,'player',allow_reset=True)
        # An already existing or partially written request never arms this watcher.
        need(g.reset_receipt(previous.nonce)=='ABSENT')
        current=self.observe();need(same(current,previous) and current.running)
    def closed_request(self,previous):
        g=self.g;current=self.observe();need(same(current,previous) and not current.running)
        m=g.source_guard(True);config,entries=self.config();need(config==previous.config);m['nonce']=previous.nonce
        g.check_closed(previous.cid);g.verify_root(m,entries,'player',allow_reset=True)
        yes=g.reset_requested(previous.cid,m)
        if yes:
            current=self.observe();need(same(current,previous) and not current.running)
        return yes
    @contextlib.contextmanager
    def bounded_calls(self,deadline):
        # Cap each actual Docker CLI invocation (including nested create/ready
        # inspections) to remaining time. Leave the original bounded cleanup
        # callable available only after this scope exits.
        g=self.g;original=g.run
        def bounded(args,timeout=60,ok=True,input_text=None):
            left=deadline-time.monotonic();need(left>0)
            result=original(args,timeout=min(timeout,left),ok=ok,input_text=input_text)
            need(time.monotonic()<deadline);return result
        g.run=bounded
        try:yield
        finally:g.run=original
    def fresh(self,previous,deadline):
        g=self.g;need(time.monotonic()<deadline and self.closed_request(previous));m=g.source_guard(True);config,entries=self.config();need(config==previous.config)
        # This is the existing launcher's exact image and installer path. New
        # generation is prepared first; old container and volume still intact.
        self.local_image();new=secrets.token_hex(16);need(new!=previous.nonce);m['nonce']=new
        g.create_volume(new)
        with tempfile.TemporaryDirectory(prefix='tlc-ground289-v2-reset-') as td:
            g.prepare_fresh(Path(td).resolve(),m,entries,'player')
        g.verify_root(m,entries,'player',fresh=True)
        # Revalidate after potentially long prefetch and just before removing the
        # exact old stopped container. Never remove its volume. Never retry.
        need(time.monotonic()<deadline and self.closed_request(previous));g.attached(new);need(self.volume_fingerprint(previous.nonce)==previous.volume)
        need(time.monotonic()<deadline);g.run(['docker','rm',previous.cid]);g.attached(previous.nonce);need(self.volume_fingerprint(previous.nonce)==previous.volume)
        # A foreign manual replacement, config drift, or timeout leaves both
        # volumes intact. No hidden attempt to recover or auto resume.
        need(time.monotonic()<deadline and self.local_scope()==previous.engine and self.config()[0]==previous.config and g.container() is None)
        g.source_guard(True);g.attached(new);g.verify_root(m,entries,'player',fresh=True)
        need(time.monotonic()<deadline and self.local_scope()==previous.engine and self.config()[0]==previous.config and g.container() is None and self.volume_fingerprint(previous.nonce)==previous.volume)
        cid=None
        try:
            with self.bounded_calls(deadline):
                need(time.monotonic()<deadline)
                cid=g.create(m,True)
                need(time.monotonic()<deadline)  # No late start after create.
                g.run(['docker','start',cid])
                need(time.monotonic()<deadline)
                g.ready(cid,'player')
                need(time.monotonic()<deadline)  # Late readiness is not success.
                o=self.observe();need(o.cid==cid and o.nonce==new and o.running and o.engine==previous.engine and o.config==previous.config and self.volume_fingerprint(previous.nonce)==previous.volume)
                need(time.monotonic()<deadline)
        except BaseException:
            # Clean stop only the exact newly owned instance, if identifiable;
            # retain both volumes even if cleanup fails. Never stop old/foreign.
            if cid is not None:
                try:
                    own=g.inspect_owned(cid,new)
                    if own['State']['Running']:g.clean_stop(cid)
                except Exception:pass
            raise

def load_launcher(path):
    need(HEX_PIN.fullmatch(LAUNCHER_SHA) and path.resolve()==path and path.is_file() and not path.is_symlink())
    st=path.lstat();need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and not getattr(st,'st_file_attributes',0)&0x400 and 0<st.st_size<=128<<10)
    data=path.read_bytes();post=path.lstat();need((st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns)==(post.st_dev,post.st_ino,post.st_size,post.st_mtime_ns) and sha(data)==LAUNCHER_SHA)
    # Execute only exact pinned source, not a path re-open race; module's HERE
    # remains its own package folder. Source is a local first-party launcher.
    import types
    g=types.ModuleType('ground_v2_sealed');g.__file__=str(path);exec(compile(data,str(path),'exec'),g.__dict__)
    need(g.SOURCE_READY and g.DOCKER_PATH_QUALIFIED and g.PROJECT==PROJECT and HEX_PIN.fullmatch(g.HOST_JAR_SHA256));return g
HEX_PIN=re.compile('[a-f0-9]{64}')
def main():
    p=argparse.ArgumentParser();p.add_argument('--watch-one-reset',action='store_true');a=p.parse_args();need(a.watch_one_reset and os.name=='nt')
    path=Path(__file__).resolve().with_name('ground-launch.py');g=load_launcher(path)
    print('Reset automatique local actif pour cette session (un seul). Fermez cette fenêtre pour annuler. Ne redémarre jamais sur un arrêt ordinaire.')
    result=Supervisor(DockerBackend(g,path)).run()
    if result=='reset_ready':print('Nouveau banc prêt. Reconnectez-vous à 127.0.0.1:25579. Ancien volume conservé.')
    else:print('Surveillance terminée sans redémarrage. Volume conservé.')
if __name__=='__main__':
    try:main()
    except (Exception,KeyboardInterrupt):print('Reset automatique non confirmé ou annulé. Sauvegardes conservées.');raise SystemExit(2)
