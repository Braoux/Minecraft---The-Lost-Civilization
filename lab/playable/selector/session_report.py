#!/usr/bin/env python3
"""Local report wrapper for exact selector launchers. No direct Docker/network APIs."""
import argparse,codecs,contextlib,hashlib,json,locale,os,re,secrets,stat,subprocess,sys,time
from pathlib import Path
# -I excludes the script directory; explicit local sibling import, never user package.
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import selector as S
from report_receipt import load_receipt,validate_receipt,render_summary
MAX_RECEIPT=16384
MAX_LINE=2048
HEX32=re.compile(r"[0-9a-f]{32}")
STAGES=set("local_config local_engine sealed_artifacts image_guard volume_guard prefetch verified_root create boot stop closed_create closed_boot closed_clean_stop closed_recheck player_create player_boot player_up player_ready player_access player_reset smoke_up smoke_ready smoke_access install closed_stop stock_exercise unknown".split())
SPACE_STAGES=set("guard local_engine sealed_artifacts image_guard prefetch prefetch_unpack prefetch_mods prefetch_installer prefetch_stage_copy prefetch_install verified_root create boot stop closed_stop_fifo closed_stop_inspect closed_stop_java_exit closed_stop_deadline closed_state_inspect closed_state_running closed_state_oom closed_state_pid closed_state_exit closed_log_read closed_log_stop closed_log_save closed_attachment unknown".split())
LABELS={"rail":"rail","civilair":"vol civil","naval":"naval","ground":"sol","train":"train Create","crew120":"train collectif Create","sub415":"sous-marin","adastra-stock":"spatial"}
PORTS={"rail":25577,"civilair":25581,"naval":25578,"ground":25579,"train":25580,"crew120":25584,"sub415":25583,"adastra-stock":25582}
class Filter:
    """Bounded line framing; raw console bytes never enter the receipt."""
    def __init__(self,profile,action):
        self.profile=profile;self.action=action;self.buf=bytearray();self.drop=False;self.markers=[]
    def add(self,m):
        if m in self.markers:return
        if len(self.markers)<19:self.markers.append(m)
        elif m.startswith('refused_') and not any(x.startswith('refused_') for x in self.markers):self.markers.append('refused_unknown')
    def feed(self,data):
        # Only LF is a line boundary; reject internal control characters.
        start=0
        while start<len(data):
            end=data.find(b'\n',start)
            part=data[start:] if end<0 else data[start:end]
            if not self.drop and len(self.buf)+len(part)<=MAX_LINE:self.buf.extend(part)
            else:self.drop=True;self.buf.clear()
            if end<0:break
            if not self.drop:self.line(bytes(self.buf).removesuffix(b'\r'))
            self.buf.clear();self.drop=False;start=end+1
    def line(self,raw):
        if not raw or any(x<32 for x in raw):return
        for encoding in ("utf-8","cp1252","cp850"):
            try:line=raw.decode(encoding)
            except UnicodeError:continue
            if self.classify(line):return
    def classify(self,line):
        p=self.profile;a=self.action
        if p=="create":
            direct={"PLAYLAB_CONFIG_PASS":"config_pass","PLAYLAB_UP_PASS mode=player":"player_up",
                    "PLAYLAB_READY_PASS mode=player":"player_ready","PLAYLAB_ACCESS_PASS mode=player":"player_access"}
            if a=="start" and line in direct:self.add(direct[line]);return True
            if a=="start" and line=="Préqualification serveur OK. Client Prism : dist/tlc-lab-core.mrpack, Java 21; serveur 127.0.0.1:25576.":
                self.add("launcher_ready_message");return True
            if a=="stop" and line in {"PLAYLAB_STOP_PASS","Laboratoire arrêté, volume conservé."}:
                self.add("stop_pass" if line=="PLAYLAB_STOP_PASS" else "launcher_stop_message");return True
            m=re.fullmatch(r"PLAYLAB_REFUSED stage=([a-z_]{1,48})",line)
        else:
            label=LABELS[p]
            if a=="start" and line==f"Labo {label} local prêt pour essai joueur : 127.0.0.1:{PORTS[p]}. Aucun test joueur n'est encore revendiqué.":
                self.add("launcher_ready_message");return True
            if a=="stop" and line==f"Labo {label} arrêté. Volume conservé.":
                self.add("launcher_stop_message");return True
            m=re.fullmatch(r"Lancement "+re.escape(label)+r" non confirmé, étape ([a-z_]{1,48})\. Volume conservé\.",line)
        if m:
            self.add("refused_"+(m.group(1) if m.group(1) in (SPACE_STAGES if p=="adastra-stock" else STAGES) else "unknown"));return True
        return False

def need(v):
    if not v:raise ValueError("report unavailable")
def identity(s):return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns)
def regular(path,limit):
    need(path.resolve(strict=True)==path);before=path.lstat()
    need(stat.S_ISREG(before.st_mode) and not S.reparse(before) and before.st_nlink==1 and before.st_size<=limit)
    with path.open("rb") as f:
        need(identity(os.fstat(f.fileno()))==identity(before));raw=f.read(limit+1)
        need(identity(os.fstat(f.fileno()))==identity(before))
    after=path.lstat();need(identity(after)==identity(before) and not S.reparse(after) and len(raw)==before.st_size)
    return raw
def safe_absent(p):return not p.exists() and not p.is_symlink()
def atomic_update(path,data,expected=None):
    """Exclusive fresh file or CAS-like cooperating-writer replacement. No scan."""
    if expected is None:
        with path.open("xb") as f:f.write(data);f.flush();os.fsync(f.fileno())
        return
    need(regular(path,MAX_RECEIPT)==expected)
    tmp=path.with_name("temporary-"+secrets.token_hex(16))
    try:
        with tmp.open("xb") as f:f.write(data);f.flush();os.fsync(f.fileno())
        need(regular(path,MAX_RECEIPT)==expected)
        os.replace(tmp,path)
    finally:
        if tmp.exists() and not tmp.is_symlink():tmp.unlink()
def base_dir():
    parent=S.canonical_root(os.environ["LOCALAPPDATA"])
    root=parent/"TLC-PlayLab-Reports"
    try:root.mkdir(mode=0o700)
    except FileExistsError:pass
    return S.canonical_root(root)
@contextlib.contextmanager
def lock(root,profile):
    # Stable local Windows advisory byte lock auto-released by process exit.
    # No stale O_EXCL pathname lock that could block a later Stop after crash.
    import msvcrt
    p=root/("lock-"+profile)
    try:fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_RDWR|os.O_BINARY,0o600);os.write(fd,b"0")
    except FileExistsError:
        s=p.lstat();need(stat.S_ISREG(s.st_mode) and not S.reparse(s) and s.st_nlink==1 and s.st_size==1)
        fd=os.open(p,os.O_RDWR|os.O_BINARY)
    locked=False
    try:
        st=p.lstat();fst=os.fstat(fd)
        need(stat.S_ISREG(st.st_mode) and not S.reparse(st) and st.st_nlink==1 and identity(st)==identity(fst))
        os.lseek(fd,0,os.SEEK_SET);msvcrt.locking(fd,msvcrt.LK_NBLCK,1);locked=True
        yield
    finally:
        if locked:
            os.lseek(fd,0,os.SEEK_SET);msvcrt.locking(fd,msvcrt.LK_UNLCK,1)
        os.close(fd)
def blank(action):
    return {"action":action,"result":"running","exit_code":None,"elapsed_seconds":None,"package_verified":False,"markers":[]}
def finish(data):
    obs=data["observations"][-1]
    if obs["result"]=="running":return "in_progress"
    if obs["result"]!="exit" or obs["exit_code"]!=0 or any(m.startswith("refused_") for m in obs["markers"]):return "incomplete"
    m=set(obs["markers"])
    if obs["action"]=="stop":return "ended" if m&{"launcher_stop_message","stop_pass"} else "incomplete"
    return "awaiting_stop" if "launcher_ready_message" in m or {"player_ready","player_access"}<=m else "incomplete"
def receipt_base(profile):
    return {"schema":1,"profile":profile["id"],"version":profile["version"],"package_sha256":profile["archive"]["sha256"],"launcher_sha256":profile["files"][profile["launcher"]]["sha256"]}
class Reports:
    def __init__(self,root,profile,action):
        self.root=root;self.base=receipt_base(profile);self.pointer=root/("pending-"+profile["id"])
        self.prior=None;self.old_json=None;self.old_text=None;self.pointer_valid=True
        data=None
        try:
            if not safe_absent(self.pointer):
                self.prior=regular(self.pointer,33);need(re.fullmatch(rb'[0-9a-f]{32}\n',self.prior))
                sid=self.prior[:-1].decode('ascii');self.path=root/('TLC-rapport-'+sid+'.json')
                raw=regular(self.path,MAX_RECEIPT);old=load_receipt(raw)
                need(old['state']=='awaiting_stop' and all(old[k]==v for k,v in self.base.items()) and old['session_id']==sid)
                if action=='stop':
                    tp=self.path.with_suffix('.txt');old_text=None
                    if not safe_absent(tp):old_text=regular(tp,MAX_RECEIPT)
                    data=old;self.old_json=raw;self.old_text=old_text
        except (OSError,ValueError,TypeError,KeyError):
            # Corrupt or stale prior pairing never authorizes reading another
            # receipt, modifying it, or skipping the ordinary direct Stop.
            # Publish a new standalone report; leave suspect pointer untouched.
            self.pointer_valid=False;data=None;self.old_json=None;self.old_text=None
        if data is None:
            sid=secrets.token_hex(16);self.path=root/("TLC-rapport-"+sid+".json")
            data={**self.base,"session_id":sid,"state":"in_progress","observations":[]}
        data["observations"].append(blank(action));self.data=data
        self.publish()
    def publish(self):
        self.data["state"]=finish(self.data);validate_receipt(self.data)
        raw=(json.dumps(self.data,ensure_ascii=True,sort_keys=True,indent=2)+"\n").encode("ascii")
        text=render_summary(self.data).encode("utf-8")
        need(len(raw)<=MAX_RECEIPT and len(text)<=MAX_RECEIPT)
        atomic_update(self.path,raw,self.old_json);self.old_json=raw
        atomic_update(self.path.with_suffix(".txt"),text,self.old_text);self.old_text=text
    def complete(self):
        self.publish()
        state=self.data["state"]
        if not self.pointer_valid:return
        if state=="awaiting_stop":
            atomic_update(self.pointer,(self.data["session_id"]+"\n").encode("ascii"),self.prior)
        elif self.data["observations"][-1]["action"]=="stop" and self.prior is not None:
            # Remove only this cooperating session's pointer, never a world.
            need(regular(self.pointer,33)==self.prior);self.pointer.unlink()
def run_launcher(root,profile,action,reports):
    ob=reports.data["observations"][-1];t=None;proc=None;f=Filter(profile["id"],action)
    try:
        args,cwd=S.argv(root,profile,action);ob["package_verified"]=True;reports.publish()
        # Unbuffer stdout for prompts, keep ordinary console stdin unchanged.
        args.insert(1,"-u")
        env={k:v for k,v in os.environ.items() if not k.upper().startswith("PYTHON")};env["PYTHONNOUSERSITE"]="1"
        t=time.monotonic();proc=subprocess.Popen(args,cwd=cwd,env=env,shell=False,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,bufsize=0)
        display=codecs.getincrementaldecoder(locale.getpreferredencoding(False))(errors='replace')
        while True:
            chunk=proc.stdout.read(4096)
            if not chunk:break
            f.feed(chunk)
            # Original console output is still shown to operator; no raw transcript in files.
            try:sys.stdout.write(display.decode(chunk));sys.stdout.flush()
            except (OSError,ValueError):pass
        try:sys.stdout.write(display.decode(b'',final=True));sys.stdout.flush()
        except (OSError,ValueError):pass
        proc.stdout.close();code=proc.wait()
        representable=type(code) is int and -(1<<31)<=code<(1<<31)
        ob.update(result='exit' if representable else 'interrupted',exit_code=code if representable else None,elapsed_seconds=min(86400,int(max(0,time.monotonic()-t))),markers=f.markers)
    except KeyboardInterrupt:
        ob.update(result="interrupted",elapsed_seconds=None if proc is None else min(86400,int(max(0,time.monotonic()-t))),markers=f.markers)
    except (OSError,ValueError,TypeError):
        ob.update(result="launch_refused" if proc is None else "interrupted",elapsed_seconds=None if proc is None else min(86400,int(max(0,time.monotonic()-t))),markers=f.markers)
    finally:
        if proc is not None and proc.stdout is not None:
            proc.stdout.close()
        # No kill, Docker command, stop, restart, or extra network by reporter.
        # If interrupted, launcher/server state remains unknown.
        reports.complete()
    print("Rapport JSON et texte créés dans le dossier local TLC-PlayLab-Reports.")
    return 0 if ob["result"]=="exit" and ob["exit_code"]==0 else 2
def main():
    parser=argparse.ArgumentParser();parser.add_argument("profile",choices=tuple(["create"]+list(LABELS)));parser.add_argument("action",choices=("start","stop"));parser.add_argument("folder");a=parser.parse_args()
    need(os.name=="nt");rows=[p for p in S.catalog() if p["id"]==a.profile and p["files"] is not None];need(len(rows)==1);profile=rows[0];root=base_dir()
    with lock(root,a.profile):
        reports=Reports(root,profile,a.action)
        return run_launcher(Path(a.folder),profile,a.action,reports)
if __name__=="__main__":
    try:raise SystemExit(main())
    except (OSError,ValueError,TypeError,KeyError,KeyboardInterrupt):
        print("Rapport indisponible ou interruption; consultez l'état avec le lanceur original. Aucun arrêt ni suppression automatique.")
        raise SystemExit(2)
