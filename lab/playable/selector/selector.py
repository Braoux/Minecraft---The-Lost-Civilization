#!/usr/bin/env python3
"""Sélecteur local TLC. Ne télécharge rien, ne manipule aucun monde."""
import hashlib,json,os,re,stat,subprocess,sys
from pathlib import Path,PurePosixPath
HERE=Path(__file__).resolve().parent
CATALOG_SHA="195d2d8a06a90ef502c1143348165b5e42f1270ae22eb68d8f185af3efda1604"
REPORTER_SHA="e859a0b2ed85c5e008e9413d44f1a21b19c4dffc1ddfdeb8fa4ee93641aafb95"
RECEIPT_SHA="cdc82858440a6ed0e546b73d10dc7630e92f5d45fc8ceb50bc270a017f7d6685"
MAX_ENTRIES=256
MAX_FILE=64<<20
HEX=re.compile(r"[a-f0-9]{64}")
class Refused(ValueError):pass
def need(v,reason):
    if not v:raise Refused(reason)
def reparse(st):return bool(getattr(st,"st_file_attributes",0)&0x400)
def safe_rel(n):
    need(type(n) is str and 0<len(n)<=240,"Chemin du paquet non autorisé.")
    p=PurePosixPath(n)
    need(not p.is_absolute() and p.parts and n=="/".join(p.parts)
         and all(re.fullmatch(r"[A-Za-z0-9._+-]+",x) and x not in (".","..") and not x.endswith(".") for x in p.parts),"Chemin du paquet non autorisé.")
    reserved={"con","prn","aux","nul",*["com"+str(i) for i in range(1,10)],*["lpt"+str(i) for i in range(1,10)]}
    need(all(x.split(".",1)[0].lower() not in reserved for x in p.parts),"Nom Windows non autorisé.")
    return p
def canonical_root(raw):
    p=Path(raw)
    need(p.is_absolute() and p==p.resolve(strict=True) and p.is_dir(),"Choisissez un dossier local existant, non lié.")
    if os.name=="nt":need(re.fullmatch(r"[A-Za-z]:",p.drive) is not None,"Les dossiers réseau ne sont pas acceptés.")
    for q in (p,*p.parents):
        st=q.lstat();need(stat.S_ISDIR(st.st_mode) and not reparse(st) and not q.is_symlink(),"Dossier lié ou redirigé refusé.")
    return p
def read_known(p,size,digest=None):
    need(p.resolve(strict=True)==p,"Fichier redirigé refusé.")
    st=p.lstat();need(stat.S_ISREG(st.st_mode) and not reparse(st) and not p.is_symlink() and st.st_nlink==1 and st.st_size==size and size<=MAX_FILE,"Fichier du paquet divergent.")
    h=hashlib.sha256()
    def identity(x):return (x.st_dev,x.st_ino,x.st_size,x.st_mtime_ns)
    with p.open("rb") as f:
        need(identity(os.fstat(f.fileno()))==identity(st),"Fichier modifié pendant le contrôle.")
        for chunk in iter(lambda:f.read(1<<20),b""):h.update(chunk)
        need(identity(os.fstat(f.fileno()))==identity(st),"Fichier modifié pendant le contrôle.")
    after=p.lstat();need(identity(st)==identity(after) and not reparse(after) and not p.is_symlink(),"Fichier modifié pendant le contrôle.")
    got=h.hexdigest()
    if digest is not None:need(got==digest,"Empreinte du paquet divergente.")
    return got
def catalog():
    p=HERE/"profiles.json";need(p.is_file() and p.stat().st_size<=65536,"Catalogue absent.")
    read_known(p,p.stat().st_size,CATALOG_SHA)
    raw=p.read_bytes();need(len(raw)<=65536 and hashlib.sha256(raw).hexdigest()==CATALOG_SHA,"Catalogue modifié.")
    data=json.loads(raw)
    need(set(data)=={"schema","profiles"} and data["schema"]==1,"Catalogue invalide.")
    ids=set();ports=set()
    for profile in data["profiles"]:
        ident=profile["id"];port=profile["port"];need(ident not in ids and port not in ports and type(port) is int and 1024<=port<=65535,"Catalogue de profils ambigu.")
        ids.add(ident);ports.add(port)
        if profile["files"] is None:continue
        files=profile["files"];need(type(files) is dict and 1<=len(files)<=MAX_ENTRIES and len({n.casefold() for n in files})==len(files),"Manifeste ambigu.")
        for n,r in files.items():
            safe_rel(n);need(type(r) is dict and set(r)=={"bytes","sha256"} and type(r["bytes"]) is int and 0<=r["bytes"]<=MAX_FILE and HEX.fullmatch(r["sha256"]),"Manifeste invalide.")
        need(all(profile[k] in files for k in ("launcher","mrpack","guide")) and profile["launcher"].endswith(".py") and profile["mrpack"].endswith(".mrpack"),"Entrée du paquet invalide.")
        for n in profile["opaque_local_files"]:safe_rel(n);need(n not in files,"Fichier local ambigu.")
    return data["profiles"]
def verify(root,profile):
    need(profile["files"] is not None,"Ce laboratoire n'est pas encore disponible.")
    root=canonical_root(root);files=profile["files"];opaque=set(profile["opaque_local_files"])
    expected_dirs={str(p) for n in set(files)|opaque for p in safe_rel(n).parents if str(p)!="."}
    seen=set();count=0;fold=set()
    def fail(_):raise Refused("Lecture du dossier non confirmée.")
    for parent,dirs,names in os.walk(root,followlinks=False,onerror=fail):
        here=Path(parent);need(here==here.resolve(strict=True),"Dossier redirigé refusé.")
        for n in dirs+names:
            path=here/n;rel=path.relative_to(root).as_posix();count+=1
            need(count<=MAX_ENTRIES and rel.casefold() not in fold,"Arborescence inattendue.")
            fold.add(rel.casefold());st=path.lstat()
            need(not reparse(st) and not path.is_symlink(),"Lien ou point de jonction refusé.")
            if n in dirs:
                need(stat.S_ISDIR(st.st_mode) and rel in expected_dirs,"Dossier supplémentaire refusé.")
            else:
                need(stat.S_ISREG(st.st_mode) and st.st_nlink==1,"Fichier non ordinaire refusé.")
                if rel in opaque:
                    # Known local Create configuration: never read its content.
                    continue
                need(rel in files,"Fichier supplémentaire refusé.")
                rec=files[rel];read_known(path,rec["bytes"],rec["sha256"]);seen.add(rel)
    need(seen==set(files),"Paquet incomplet ; vérifiez le dossier de décompression.")
    return root
def argv(root,profile,action,python=sys.executable):
    need(action in ("start","stop"),"Action non autorisée.")
    root=verify(root,profile)
    exe=Path(python).resolve(strict=True);need(exe.is_absolute() and exe.is_file(),"Python local indisponible.")
    entry=root.joinpath(*safe_rel(profile["launcher"]).parts)
    return [str(exe),"-I","-B",str(entry),action],entry.parent
def bundled_folder(base,profile):
    """Only the fixed adjacent labs/<id> location; never search disks."""
    ident=profile["id"]
    need(type(ident) is str and re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,48}",ident),"Identifiant du laboratoire invalide.")
    base=canonical_root(base)
    labs=base/"labs"
    try:labs.lstat()
    except FileNotFoundError:return None
    canonical_root(labs)
    candidate=labs/ident
    try:candidate.lstat()
    except FileNotFoundError:return None
    return verify(candidate,profile)
def select_folder(base,profile,remembered):
    # A valid saved manual folder takes precedence. A missing/stale choice
    # never masks an exact adjacent omnibus folder. No config is written here.
    invalid=False
    if remembered is not None:
        try:return verify(Path(remembered),profile),"Dossier choisi"
        except (OSError,ValueError,TypeError):invalid=True
    try:
        bundled=bundled_folder(base,profile)
        if bundled is not None:return bundled,"Dossier groupé"
    except (OSError,ValueError,TypeError):invalid=True
    return None,"Dossier divergent / incomplet" if invalid else "Dossier non choisi"
def launch(root,profile,action):
    need(os.name=="nt","Le lancement depuis le sélecteur est réservé à Windows.")
    # Reporter verifies selected package with argv() before executing original code.
    need(action in ('start','stop') and profile['files'] is not None,'Action non autorisée.')
    report=HERE/'session_report.py';read_known(report,12921,REPORTER_SHA)
    read_known(HERE/'report_receipt.py',12082,RECEIPT_SHA)
    exe=Path(sys.executable).resolve(strict=True);need(exe.is_absolute() and exe.is_file(),'Python local indisponible.')
    args=[str(exe),'-I','-B',str(report),profile['id'],action,str(root)]
    env={k:v for k,v in os.environ.items() if not k.upper().startswith('PYTHON')}
    env['PYTHONNOUSERSITE']='1'
    return subprocess.Popen(args,cwd=HERE,env=env,shell=False,creationflags=subprocess.CREATE_NEW_CONSOLE)
def remember_file():
    need(os.name=="nt","Configuration locale Windows uniquement.")
    home=canonical_root(os.environ["LOCALAPPDATA"])
    root=home/"TLC-PlayLab-Selector"
    try:root.mkdir(mode=0o700)
    except FileExistsError:pass
    root=canonical_root(root);return root/"folders.json"
def load_folders():
    try:
        p=remember_file()
        if not p.exists() and not p.is_symlink():return {}
        st=p.lstat();need(stat.S_ISREG(st.st_mode) and not reparse(st) and not p.is_symlink() and st.st_nlink==1 and st.st_size<=8192,"Configuration locale invalide.")
        data=json.loads(p.read_bytes())
        need(type(data) is dict and all(type(k) is str and type(v) is str and len(v)<=1024 for k,v in data.items()),"Configuration locale invalide.")
        return data
    except (OSError,ValueError,TypeError):return {}
def save_folders(folders):
    p=remember_file()
    if p.exists() or p.is_symlink():
        st=p.lstat();need(stat.S_ISREG(st.st_mode) and not reparse(st) and not p.is_symlink() and st.st_nlink==1,"Configuration locale invalide.")
    tmp=p.with_name("folders.new")
    data=(json.dumps(folders,ensure_ascii=True,sort_keys=True)+"\n").encode("ascii");need(len(data)<=8192,"Configuration locale trop grande.")
    with tmp.open("xb") as f:f.write(data)
    os.replace(tmp,p)
def main():
    if os.name!="nt":
        print("Ce sélecteur est prévu pour Windows. Les lanceurs restent utilisables selon leurs guides.");return 2
    try:import tkinter as tk;from tkinter import ttk,filedialog,messagebox
    except ImportError:
        print("Interface Tkinter indisponible ; utilisez les lanceurs des ZIP téléchargés.");return 2
    profiles=catalog();folders=load_folders();root=tk.Tk();root.title("TLC — Sélecteur de laboratoires");root.geometry("920x710")
    ttk.Label(root,text="Choisissez un laboratoire",font=("Segoe UI",18,"bold")).pack(pady=(13,4))
    ttk.Label(root,text="ZIPs séparés • Importez le bon pack dans Prism • État serveur non inspecté").pack(pady=(0,12))
    ttk.Label(root,text="Aucun joueur réel qualifié par le sélecteur. Les laboratoires restent séparés de la campagne.",wraplength=860).pack()
    def open_reports():
        try:os.startfile(str(canonical_root(Path(os.environ['LOCALAPPDATA']).resolve()/'TLC-PlayLab-Reports')),'open')
        except (OSError,ValueError):messagebox.showinfo('Rapports','Aucun dossier de rapport disponible. Démarrez ou arrêtez un laboratoire avec ce sélecteur.')
    ttk.Button(root,text='Ouvrir les rapports de session',command=open_reports).pack(pady=5)
    viewport=ttk.Frame(root);viewport.pack(fill="both",expand=True)
    canvas=tk.Canvas(viewport,highlightthickness=0);scroll=ttk.Scrollbar(viewport,orient="vertical",command=canvas.yview)
    canvas.configure(yscrollcommand=scroll.set);scroll.pack(side="right",fill="y");canvas.pack(side="left",fill="both",expand=True)
    frame=ttk.Frame(canvas,padding=10);frame_id=canvas.create_window((0,0),window=frame,anchor="nw")
    frame.bind("<Configure>",lambda _event:canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.bind("<Configure>",lambda event:canvas.itemconfigure(frame_id,width=event.width))
    records={};live={}
    def copy(text):
        root.clipboard_clear();root.clipboard_append(text);root.update_idletasks()
    def validate(p):
        key=p["id"];v=records[key]["status"];raw=folders.get(key)
        if p["files"] is None:v.set("Indisponible — paquet à venir");return None
        path,source=select_folder(HERE,p,raw)
        if path is None:v.set(source);return None
        v.set(source+" vérifié — serveur inconnu");return path
    def choose(p):
        raw=filedialog.askdirectory(title="Dossier extrait : "+p["name"])
        if not raw:return
        try:
            path=canonical_root(Path(raw));verify(path,p);folders[p["id"]]=str(path);save_folders(folders)
        except (OSError,ValueError) as ex:messagebox.showerror("Paquet non vérifié",str(ex) if isinstance(ex,Refused) else "Dossier non accessible.");return
        validate(p)
    def action(p,what):
        try:
            path=validate(p);key=p['id']
            if path is None and what in ('start','stop'):
                # Record a failed verification of a previously selected/grouped
                # folder; the pinned reporter never executes divergent files.
                if key in folders:path=Path(folders[key])
                else:
                    need(re.fullmatch(r'[a-z0-9][a-z0-9_-]{0,48}',key),'Profil invalide.')
                    candidate=HERE/'labs'/key
                    if candidate.exists() or candidate.is_symlink():path=candidate
            need(path is not None,"Choisissez d'abord le bon dossier extrait.")
            if what=="open":os.startfile(str(canonical_root(path)),"open")
            elif what=="pack":copy(str(canonical_root(path).joinpath(*safe_rel(p["mrpack"]).parts)));messagebox.showinfo("Prism","Chemin du .mrpack copié. Importez-le dans une nouvelle instance Prism.")
            else:
                prior=live.get(key)
                need(prior is None or prior.poll() is not None,"Un lanceur de ce laboratoire est encore ouvert. Terminez sa commande avant de recommencer.")
                live[key]=launch(path,p,what)
                records[key]["status"].set("Console lancée — rapport local automatique, état serveur non confirmé ici")
        except (OSError,ValueError) as ex:messagebox.showerror("Action non effectuée",str(ex) if isinstance(ex,Refused) else "Action locale non confirmée.")
    for p in profiles:
        key=p["id"];box=ttk.LabelFrame(frame,text=p["name"],padding=8);box.pack(fill="x",pady=4)
        ttk.Label(box,text=p["profile"]+" • "+p["status"],wraplength=860).pack(anchor="w")
        row=ttk.Frame(box);row.pack(fill="x",pady=3)
        v=tk.StringVar(value="");records[key]={"status":v}
        ttk.Label(row,textvariable=v).pack(side="left")
        if p["files"] is not None:
            for label,cb in (("Choisir dossier",lambda p=p:choose(p)),("Dossier",lambda p=p:action(p,"open")),("Pack Prism",lambda p=p:action(p,"pack")),("Démarrer",lambda p=p:action(p,"start")),("Arrêter",lambda p=p:action(p,"stop")),("Copier adresse",lambda p=p:copy("127.0.0.1:"+str(p["port"])))):
                ttk.Button(row,text=label,command=cb).pack(side="right",padx=2)
            ttk.Label(box,text="127.0.0.1:"+str(p["port"])+" • "+p["retention"],wraplength=840).pack(anchor="w")
        else:ttk.Label(box,text="Port prévu : "+str(p["port"])+" ; aucun lancement disponible.").pack(anchor="w")
        validate(p)
    root.mainloop();return 0
if __name__=="__main__":
    try:raise SystemExit(main())
    except (OSError,ValueError,TypeError,KeyError):
        print("Sélecteur non disponible. Utilisez les guides des ZIPs téléchargés.",file=sys.stderr);raise SystemExit(2)
