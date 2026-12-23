#!/usr/bin/env python3
"""Dedicated TLC Playlab control; never target another Compose project/world."""
import argparse, ast, gzip, hashlib, io, json, os, re, secrets, shlex, stat, subprocess, sys, threading, time, zlib
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
ENVFILE=HERE/'.env'
PROJECT='tlc-playlab-284-v5'
PORT=25576
STAGE='guard'
HUB_LAYOUT_COUNT=9
STATION_LAYOUT_COUNT=27
SERVER_IMAGE='docker.io/itzg/minecraft-server:2026.12.0-java21@sha256:b3f2444c7103216e6786d4bc4803881263e56a6820e2177db903fd2d7425a456'
PUBLIC_INPUT_SHA256={
 "datapack/data/minecraft/tags/function/tick.json": "46e2c370df7db1daa2a071b4138b3e4ad4aba7e26e7777bd760f7a2b8877c2bf",
 "datapack/data/tlc_playlab/function/build_hub.mcfunction": "f914783ab9962aedf5e806ec13857215b4f49b96eb1ce8d7b804e1decc2b8991",
 "datapack/data/tlc_playlab/function/build_station.mcfunction": "edcfbe00fb9d26a5bd4f74ca6c2c334a8b7f407fc40a221a3c06444cada3b960",
 "datapack/data/tlc_playlab/function/enter_station.mcfunction": "9ec7ade406889c9e44da937ac1eea4392347c23b41fac138dd28374a62cfc6d9",
 "datapack/data/tlc_playlab/function/install.mcfunction": "6948da6c7b6b557dfafc7637bd5f2934b36f5d010e23c6521022a19816727710",
 "datapack/data/tlc_playlab/function/private/finish_install.mcfunction": "ba5aa0cae18fe9e07247e9edf5cc0ea0502898525cd9ea001bb3eeb441c1f472",
 "datapack/data/tlc_playlab/function/private/install.mcfunction": "50f2f6a0a4a1018ff6eb64c42f06f8ed3738c763f073b53ee97df8b0e085cade",
 "datapack/data/tlc_playlab/function/reset_station.mcfunction": "c4808ee417e86ecb4a5ac7e4e5eaf62edc57630a1c18af456751d812211b58fd",
 "datapack/data/tlc_playlab/function/return_hub.mcfunction": "0ffd753f4a6f9599107266ec64579c36b4967c984b77190e8fbc50ed83e18af4",
 "datapack/data/tlc_playlab/function/smoke_layout.mcfunction": "3080b29be94d32169979d281142c4ee1d464c29668362c5a9867d0287a5eaf9e",
 "datapack/data/tlc_playlab/function/smoke.mcfunction": "dafc2950263547ec04ba8569dcf3779a5d8f0e09e84930a19baed1224483c532",
 "datapack/data/tlc_playlab/function/tick.mcfunction": "bd50c12b1a12e27197841f2a57e32808586ba2acbf1b7602f69fe1b044d98ba5",
 "datapack/pack.mcmeta": "51f9578635af0c826549d6f5cf07af249c02e75721562006ba2ffd2d31b19f94",
 "empty-whitelist.json": "37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570"
}
CORE_MRPACK_SHA256='bb131536dd0024e3bed59836cab048b29adf9150ece062279c9b8d2209fb539e'
CORE_INDEX_SHA256='83038ec01b92dce0f2504f4563b18e4a4845063b7d9505627d150d9cdb31b80e'
PACK_BUILD_SHA256='05b06450722f552d2198f1810dc10f368e76b3c93d37182c7f1ce9b72c5ca05c'
class Refused(RuntimeError):pass
def need(v,msg):
 if not v:raise Refused(msg)
def cmd(args,timeout=60,ok=True,env=None):
 p=subprocess.run(args,cwd=ROOT,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                  text=True,timeout=timeout,env=env)
 if ok:need(p.returncode==0,'Commande en échec; consulter les logs locaux.')
 return p
# #406: Windows path stat and descriptor identity APIs are not interchangeable.
# Use native FileIdInfo on read-only handles, not a bypass of the identity guard.
_WIN=None
def win_api():
 global _WIN
 if _WIN is not None:return _WIN
 import ctypes,msvcrt
 from ctypes import wintypes
 class Id(ctypes.Structure):
  _fields_=[("volume",ctypes.c_uint64),("file",ctypes.c_ubyte*16)]
 class Basic(ctypes.Structure):
  _fields_=[("created",ctypes.c_int64),("access",ctypes.c_int64),("write",ctypes.c_int64),("changed",ctypes.c_int64),("attributes",ctypes.c_uint32)]
 class Standard(ctypes.Structure):
  _fields_=[("allocation",ctypes.c_int64),("size",ctypes.c_int64),("links",ctypes.c_uint32),("delete_pending",ctypes.c_ubyte),("directory",ctypes.c_ubyte)]
 need(tuple(ctypes.sizeof(t) for t in (Id,Basic,Standard))==(24,40,24),'ABI Windows non confirmée.')
 dll=ctypes.WinDLL("Kernel32",use_last_error=True)
 create=dll.CreateFileW;create.argtypes=(wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD,ctypes.c_void_p,wintypes.DWORD,wintypes.DWORD,wintypes.HANDLE);create.restype=wintypes.HANDLE
 close=dll.CloseHandle;close.argtypes=(wintypes.HANDLE,);close.restype=wintypes.BOOL
 kind=dll.GetFileType;kind.argtypes=(wintypes.HANDLE,);kind.restype=wintypes.DWORD
 info=dll.GetFileInformationByHandleEx;info.argtypes=(wintypes.HANDLE,ctypes.c_int,ctypes.c_void_p,wintypes.DWORD);info.restype=wintypes.BOOL
 drive=dll.GetDriveTypeW;drive.argtypes=(wintypes.LPCWSTR,);drive.restype=wintypes.UINT
 def open_read(path):
  need(re.fullmatch(r"[A-Za-z]:\\",path.anchor) and drive(path.anchor) in (2,3),'Extraire le ZIP sur un disque local Windows, hors emplacement réseau.')
  # Open leaf itself, share read only, do not allow writes or deletion during read.
  h=create(str(path),0x80000000,1,None,3,0x00200000,None)
  need(h not in (None,ctypes.c_void_p(-1).value),'Fichier local inaccessible sous Windows ; extraire le ZIP dans un dossier local.')
  try:fd=msvcrt.open_osfhandle(h,os.O_RDONLY|os.O_BINARY)
  except (OSError,ValueError,OverflowError):close(h);raise
  try:return os.fdopen(fd,"rb")
  except (OSError,ValueError,TypeError):os.close(fd);raise
 def snap(fp):
  h=wintypes.HANDLE(msvcrt.get_osfhandle(fp.fileno()));need(kind(h)==1,'Fichier Windows non ordinaire.')
  i,b,s=Id(),Basic(),Standard()
  for k,o in ((18,i),(0,b),(1,s)):need(info(h,k,ctypes.byref(o),ctypes.sizeof(o)),'Identité Windows non disponible.')
  fid=bytes(i.file);need(any(fid) and s.size>=0 and s.links==1 and not s.delete_pending and not s.directory and not b.attributes&(0x400|0x10),'Lien, dossier ou fichier Windows non ordinaire.')
  return (int(i.volume),fid,int(s.size),int(s.links),int(b.created),int(b.write),int(b.changed),int(b.attributes))
 _WIN=(open_read,snap);return _WIN
def windows_read(path,limit):
 path=Path(path);need(path.is_absolute() and path.resolve()==path,'Chemin local inattendu.')
 def path_stat():
  for q in reversed((path,*path.parents)):
   st=q.lstat();need(not q.is_symlink() and not getattr(st,"st_file_attributes",0)&0x400,'Lien ou jonction Windows refusé ; extraire le ZIP dans un dossier local.')
  st=path.lstat();need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size<=limit,'Fichier local invalide.')
  return (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
 before=path_stat();open_read,snap=win_api()
 with open_read(path) as f:
  token=snap(f);need(token[2]==before[2],'Taille de fichier locale divergente.')
  def unchanged():
   need(path_stat()==before and snap(f)==token,'Fichier local modifié pendant lecture.')
   with open_read(path) as check:need(snap(check)==token,'Fichier local remplacé pendant lecture.')
   need(path_stat()==before and snap(f)==token,'Fichier local modifié pendant lecture.')
  unchanged();data=f.read(limit+1);need(len(data)==before[2],'Lecture de fichier local divergente.');unchanged()
 need(path_stat()==before,'Fichier local remplacé après lecture.')
 return data
def readonly_public_input(path,expected,grant=False):
 if os.name=='nt':
  need(hashlib.sha256(windows_read(path,2<<20)).hexdigest()==expected,'Empreinte publique divergente.');return
 # Only call for exact allowlisted public input files, never .env or a world.
 need(path.resolve()==path and path.is_absolute(),'Chemin public inattendu.')
 st=path.lstat()
 need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size<=2<<20,'Entrée publique invalide.')
 if os.name=='posix':need(st.st_uid==os.getuid(),'Propriétaire entrée publique inattendu.')
 flags=os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)
 fd=os.open(path,flags)
 with os.fdopen(fd,'rb') as f:
  current=os.fstat(f.fileno())
  need((st.st_dev,st.st_ino)==(current.st_dev,current.st_ino),'Entrée publique remplacée.')
  need(hashlib.sha256(f.read((2<<20)+1)).hexdigest()==expected,'Empreinte publique divergente.')
  if grant and os.name=='posix':
   # Owner can maintain source; server UID can read, readonly bind denies writes.
   os.fchmod(f.fileno(),0o644)
   need(stat.S_IMODE(os.fstat(f.fileno()).st_mode)==0o644,'Mode entrée publique divergent.')
  f.seek(0)
  need(hashlib.sha256(f.read((2<<20)+1)).hexdigest()==expected,'Contenu changé pendant préparation.')
 # Re-open path only after ensuring the descriptor still names the same inode.
 now=path.lstat()
 need((st.st_dev,st.st_ino)==(now.st_dev,now.st_ino) and not path.is_symlink(),'Entrée publique remplacée après préparation.')

def checked_datapack_dirs():
 root=HERE/'datapack'
 want_files={HERE/x for x in PUBLIC_INPUT_SHA256 if x.startswith('datapack/')}
 want_dirs={root}
 for f in want_files:
  want_dirs.update(d for d in f.parents if d.is_relative_to(root))
 got_dirs=set();got_files=set()
 for p in (root,*root.rglob('*')):
  need(p.resolve()==p and not p.is_symlink(),'Lien symbolique datapack refusé.')
  st=p.lstat()
  if stat.S_ISDIR(st.st_mode):got_dirs.add(p)
  elif stat.S_ISREG(st.st_mode):got_files.add(p)
  else:raise Refused('Entrée datapack non ordinaire.')
 need(want_dirs==got_dirs and want_files==got_files,'Arborescence datapack divergente.')
 return sorted(got_dirs,key=lambda p:(len(p.parts),str(p)))

def prepare_public_inputs():
 dp_dirs=checked_datapack_dirs()
 exact={HERE/rel:h for rel,h in PUBLIC_INPUT_SHA256.items()}
 exact[ROOT/'dist/tlc-lab-core.mrpack']=CORE_MRPACK_SHA256
 # First verify ALL exact content without changing permissions.
 for path,h in exact.items():readonly_public_input(path,h)
 if os.name=='posix':
  for directory in dp_dirs:
   st=directory.lstat()
   need(stat.S_ISDIR(st.st_mode) and st.st_uid==os.getuid(),'Dossier datapack invalide.')
   fd=os.open(directory,os.O_RDONLY|getattr(os,'O_DIRECTORY',0)|getattr(os,'O_NOFOLLOW',0))
   try:
    ds=os.fstat(fd)
    need((st.st_dev,st.st_ino)==(ds.st_dev,ds.st_ino),'Dossier datapack remplacé.')
    os.fchmod(fd,0o755)
    need(stat.S_IMODE(os.fstat(fd).st_mode)==0o755,'Mode dossier datapack divergent.')
   finally:os.close(fd)
 for path,h in exact.items():readonly_public_input(path,h,grant=True)
 need(checked_datapack_dirs()==dp_dirs,'Arborescence datapack changée.')
 print(f'PLAYLAB_PUBLIC_INPUTS_PASS files={len(exact)}',flush=True)

def local_docker():
 global STAGE
 STAGE='docker_environment'
 need(not os.environ.get('DOCKER_HOST'),'DOCKER_HOST hérité : refus du moteur distant.')
 STAGE='docker_context'
 try:r=cmd(['docker','context','inspect','--format','{{json .Endpoints.docker.Host}}'],ok=False)
 except FileNotFoundError:raise Refused('Docker Desktop est absent ou sa commande est introuvable. Installez ou ouvrez Docker Desktop.') from None
 need(r.returncode==0,'Impossible de lire le contexte Docker. Ouvrez Docker Desktop et attendez son démarrage.')
 endpoint=json.loads(r.stdout)
 need(isinstance(endpoint,str) and (endpoint.startswith('unix://') or endpoint.startswith('npipe:////./pipe/')),
      'Contexte Docker non local : refus.')
 STAGE='docker_version'
 r=cmd(['docker','version','--format','{{.Server.Version}}'],ok=False)
 need(r.returncode==0,'Le moteur Docker ne répond pas. Ouvrez Docker Desktop et attendez que le moteur soit prêt.')
 ver=r.stdout.strip()
 m=re.match(r'^(\d+)\.(\d+)\.(\d+)',ver)
 need(m and tuple(map(int,m.groups()))>=(28,0,0),'Docker Engine 28.0.0 minimum.')
def identities(raw,allow_empty=False):
 if raw=='' and allow_empty:return ''
 names=raw.split(',')
 need(1<=len(names)<=4 and all(re.fullmatch(r'[A-Za-z0-9_]{3,16}',n) for n in names)
      and len({n.lower() for n in names})==len(names),'Pseudos Minecraft Java invalides ou dupliqués.')
 return raw
def configure(whitelist,ci=False):
 global STAGE
 STAGE='local_config_create'
 if not ENVFILE.exists():
  need(ci or whitelist is not None,'Premier lancement : --whitelist Pseudo[,AutrePseudo].')
  raw='' if ci else identities(whitelist)
  flags=os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,'O_NOFOLLOW',0)
  fd=os.open(ENVFILE,flags,0o600)
  with os.fdopen(fd,'w',encoding='ascii') as f:
   f.write('PLAYLAB_WHITELIST='+raw+'\nPLAYLAB_RCON_PASSWORD='+secrets.token_hex(24)+'\n')
 STAGE='local_config_read'
 if os.name=='nt':
  raw=windows_read(ENVFILE,2048)
 else:
  st=ENVFILE.lstat()
  need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size<=2048,'Configuration locale invalide.')
  need(st.st_uid==os.getuid() and stat.S_IMODE(st.st_mode)&0o077==0,'Configuration POSIX non privée; permissions refusées.')
  fd=os.open(ENVFILE,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0))
  with os.fdopen(fd,'rb') as f:
   st2=os.fstat(f.fileno())
   need((st.st_dev,st.st_ino)==(st2.st_dev,st2.st_ino),'Configuration remplacée pendant lecture.')
   raw=f.read(2049);need(len(raw)==st.st_size,'Configuration modifiée pendant lecture.')
 STAGE='local_config_validate'
 try:
  lines=raw.decode('ascii').splitlines()
  pairs=[line.split('=',1) for line in lines]
  need(len(pairs)==2 and all(len(pair)==2 for pair in pairs) and len({pair[0] for pair in pairs})==2,'Configuration locale invalide.')
  data=dict(pairs)
 except UnicodeError:raise Refused('Configuration locale invalide. Conservez le fichier et contactez le support.') from None
 need(set(data)=={'PLAYLAB_WHITELIST','PLAYLAB_RCON_PASSWORD'},'Configuration locale invalide.')
 identities(data['PLAYLAB_WHITELIST'],allow_empty=ci)
 need(not ci or data['PLAYLAB_WHITELIST']=='','CI refuse les identités joueur.')
 need(re.fullmatch(r'[a-f0-9]{48}',data['PLAYLAB_RCON_PASSWORD']),'Secret local invalide.')
 if whitelist is not None:need(data['PLAYLAB_WHITELIST']==identities(whitelist),'Whitelist existante différente; modifier seulement ce fichier local, serveur arrêté.')
 return data
MODE='smoke'
def compose(args,timeout=60,ok=True):
 # Never inherit the two secret/identity substitution variables.
 env={k:v for k,v in os.environ.items() if k not in ('PLAYLAB_WHITELIST','PLAYLAB_RCON_PASSWORD','COMPOSE_PROJECT_NAME','COMPOSE_FILE','COMPOSE_PROFILES','COMPOSE_ENV_FILES')}
 return cmd(['docker','compose','-p',PROJECT,'--project-directory',str(HERE),
             '-f',str(HERE/('compose.player.yaml' if MODE=='player' else 'compose.yaml')),'--env-file',str(ENVFILE),*args],timeout,ok,env)
def validate(data):
 d=json.loads(compose(['config','--format','json']).stdout)
 need(d['name']==PROJECT and set(d['services'])=={'minecraft'},'Projet Compose inattendu.')
 s=d['services']['minecraft'];e=s['environment'];ports=s.get('ports',[])
 need(s['image']==SERVER_IMAGE and s.get('network_mode','')!='host','Image ou réseau inattendu.')
 if MODE=='player':
  need(len(ports)==1 and ports[0]['host_ip']=='127.0.0.1' and int(ports[0]['published'])==PORT
       and int(ports[0]['target'])==25565,'Port non local.')
  need(bool(data['PLAYLAB_WHITELIST']) and e['WHITELIST']==data['PLAYLAB_WHITELIST']
       and e['OVERRIDE_WHITELIST']=='TRUE','Whitelist joueur non conforme.')
 else:
  need(not ports and not e.get('WHITELIST'),'Le smoke ne publie aucun port et ne doit contenir aucune identité.')
 need(e['TYPE']=='MODRINTH' and e['VERSION']=='1.21.1' and e['NEOFORGE_VERSION']=='21.1.268'
      and e['MODRINTH_MODPACK']=='/pack/tlc-lab-core.mrpack' and e['LEVEL']=='tlc-playlab-284-v1'
      and e['ONLINE_MODE']==e['ENABLE_WHITELIST']==e['ENFORCE_WHITELIST']=='TRUE'
      and e['RCON_PASSWORD']==data['PLAYLAB_RCON_PASSWORD'] and e['MAX_PLAYERS']=='4','Paramètres non conformes.')
 vols={v['target']:v for v in s['volumes']}
 need(set(vols)=={'/data','/pack/tlc-lab-core.mrpack'},'Montages inattendus.')
 need(vols['/data']['type']=='volume' and vols['/data']['source']=='playlab-data'
      and d['volumes']['playlab-data']['name']==PROJECT+'_playlab-data','Volume non dédié.')
 need(vols['/pack/tlc-lab-core.mrpack']['type']=='bind' and vols['/pack/tlc-lab-core.mrpack'].get('read_only') is True
      and Path(vols['/pack/tlc-lab-core.mrpack']['source']).resolve()==(ROOT/'dist/tlc-lab-core.mrpack').resolve(),'Entrée Core non protégée.')
 need(e['UID']==e['GID']=='1000','Identité serveur divergente.')
 # If preexisting, require this specific Compose project's own volume label.
 v=cmd(['docker','volume','inspect',PROJECT+'_playlab-data'],ok=False)
 if v.returncode==0:check_volume(v.stdout)

def check_volume(raw):
 attrs=json.loads(raw)
 need(len(attrs)==1 and attrs[0].get('Name')==PROJECT+'_playlab-data'
      and attrs[0].get('Labels',{}).get('com.docker.compose.project')==PROJECT
      and attrs[0].get('Labels',{}).get('com.docker.compose.volume')=='playlab-data'
      and attrs[0].get('Driver')=='local' and not attrs[0].get('Options'),'Volume non identifié ou externe.')

def running_id():
 p=compose(['ps','--status','running','-q','minecraft'],ok=False)
 need(p.returncode==0,'État Docker non lisible.')
 ids=p.stdout.split()
 need(len(ids)<=1 and all(re.fullmatch('[a-f0-9]{12,64}',i) for i in ids),'Instance dédiée ambiguë.')
 return ids[0] if ids else None

def seed_fixture_commands():
 # Only reviewed, hard-pinned public inputs; names have no shell metacharacters.
 fixture={k.removeprefix('datapack/'):v for k,v in PUBLIC_INPUT_SHA256.items() if k.startswith('datapack/')}
 need(len(fixture)==13 and all(re.fullmatch(r'[A-Za-z0-9._/-]+',name) and '..' not in name.split('/')
     and re.fullmatch('[a-f0-9]{64}',h) for name,h in fixture.items()),'Fixture invalide.')
 dirs={''}
 for name in fixture:
  dirs.update(str(parent) for parent in Path(name).parents if str(parent)!='.')
 # Paths are POSIX even if the Python launcher runs on Windows.
 dirs={d.replace('\\','/') for d in dirs}
 sorted_dirs=sorted(dirs,key=lambda d:(d.count('/'),len(d),d))
 checks='\n'.join(f'{h}  {name}' for name,h in sorted(fixture.items()))+'\n'
 marker='TLC_PLAYLAB_284_V5:'+hashlib.sha256(checks.encode()).hexdigest()
 return fixture,sorted_dirs,checks,marker

def seed_volume():
 # Create stopped dedicated Compose service first; no nested /data bind.
 need(MODE=='smoke' and running_id() is None,'Instance active avant préseed.')
 compose(['create','--force-recreate','minecraft'],timeout=600)
 need(running_id() is None,'Instance créée mais active.')
 result=compose(['ps','-a','-q','minecraft'],ok=False)
 ids=result.stdout.split()
 need(result.returncode==0 and len(ids)==1 and re.fullmatch('[a-f0-9]{12,64}',ids[0]),'Conteneur préparé ambigu.')
 info=json.loads(cmd(['docker','inspect','--format','{{json .Config.Labels}}',ids[0]]).stdout)
 need(info.get('com.docker.compose.project')==PROJECT and info.get('com.docker.compose.service')=='minecraft','Conteneur non identifié.')
 bindings=json.loads(cmd(['docker','inspect','--format','{{json .HostConfig.PortBindings}}',ids[0]]).stdout)
 need(not bindings,'Le conteneur préseedable expose un port.')
 check_volume(cmd(['docker','volume','inspect',PROJECT+'_playlab-data']).stdout)
 attached=cmd(['docker','ps','-a','--no-trunc','--filter','volume='+PROJECT+'_playlab-data','--format','{{.ID}}']).stdout.split()
 need(attached==ids,'Volume associé à un autre conteneur.')
 fixture,dirs,checks,marker=seed_fixture_commands()
 dp=HERE/'datapack';empty=HERE/'empty-whitelist.json'
 need(all(',' not in str(x) and '\n' not in str(x) for x in (dp,empty)),'Chemin Docker source ambigu.')
 verify_inputs="cd /fixture\nsha256sum -c - <<'CHECKS'\n"+checks+"CHECKS\n"
 verify_inputs+=f"test $(find /fixture -type f | wc -l) = {len(fixture)}\n"
 verify_inputs+=f"test $(sha256sum /fixture-empty.json | cut -d ' ' -f1) = {PUBLIC_INPUT_SHA256['empty-whitelist.json']}\n"
 verify_inputs+="test \"$(cat /fixture-empty.json)\" = '[]'\n"
 verify_inputs+='test -z "$(find /fixture ! -type d ! -type f -print -quit)"\n'
 verify_dest="cd /data/tlc-playlab-284-v1/datapacks/tlc_playlab\nsha256sum -c - <<'CHECKS'\n"+checks+"CHECKS\n"
 verify_dest+=f"test $(find . -type f | wc -l) = {len(fixture)}\n"
 verify_dest+=f"test $(find . -type d | wc -l) = {len(dirs)}\n"
 verify_dest+='test -z "$(find . ! -type d ! -type f -print -quit)"; test -z "$(find . -type f -links +1 -print -quit)"\n'
 dest='/data/tlc-playlab-284-v1/datapacks/tlc_playlab'
 create_files='install -d -o 1000 -g 1000 -m 0755 /data/tlc-playlab-284-v1 /data/tlc-playlab-284-v1/datapacks\n'
 for rel in dirs:create_files+='install -d -o 1000 -g 1000 -m 0755 '+shlex.quote(dest+('/'+rel if rel else ''))+'\n'
 for rel in sorted(fixture):create_files+='install -o 1000 -g 1000 -m 0644 '+shlex.quote('/fixture/'+rel)+' '+shlex.quote(dest+'/'+rel)+'\n'
 # Fresh only: own /data root precisely, never chown arbitrary trees. Existing
 # world is accepted only with the version seal, exact fixture and no links.
 root_script="""set -euo pipefail
stage=inputs
trap 'printf "PLAYLAB_PRESEED_REFUSED stage=%s\\n" "$stage"' ERR
"""+verify_inputs+"""stage=volume_guard
seal=/data/.tlc-playlab-v5-seeded
test -z "$(find /data -mindepth 1 -maxdepth 1 -type l -print -quit)"
if test -e "$seal"; then
  test -f "$seal"; test ! -L "$seal"; test "$(stat -c %u:%g:%h "$seal")" = 0:0:1
  test "$(cat "$seal")" = """+shlex.quote(marker)+"""
  test "$(stat -c %u:%g /data)" = 1000:1000
  for d in /data/tlc-playlab-284-v1 /data/tlc-playlab-284-v1/datapacks /data/tlc-playlab-284-v1/datapacks/tlc_playlab; do
    test -d "$d"; test ! -L "$d"; test "$(realpath "$d")" = "$d"; test "$(stat -c %u:%g "$d")" = 1000:1000
  done
  test -z "$(find /data/tlc-playlab-284-v1 -type l -print -quit)"
  stage=existing_fixture
"""+verify_dest+"""
  test -f /data/ops.json; test ! -L /data/ops.json; test "$(stat -c %h /data/ops.json)" = 1
  test "$(stat -c %s /data/ops.json)" -le 1024
  test "$(tr -d '[:space:]' </data/ops.json)" = '[]'
  test -f /data/whitelist.json; test ! -L /data/whitelist.json; test "$(stat -c %h /data/whitelist.json)" = 1
else
  test -z "$(find /data -mindepth 1 -maxdepth 1 -print -quit)"
  stage=fresh_fixture
  chown 1000:1000 /data
"""+create_files+"""
  install -o 1000 -g 1000 -m 0644 /fixture-empty.json /data/ops.json
  printf '%s\\n' """+shlex.quote(marker)+""" > "$seal"
  chown 0:0 "$seal"; chmod 0444 "$seal"
fi
stage=fixture_verify
"""+verify_dest+"""
stage=empty_whitelist
test ! -e /data/.tlc-whitelist-v5.tmp; test ! -L /data/.tlc-whitelist-v5.tmp
install -o 1000 -g 1000 -m 0644 /fixture-empty.json /data/.tlc-whitelist-v5.tmp
mv -T /data/.tlc-whitelist-v5.tmp /data/whitelist.json
test "$(cat /data/whitelist.json)" = '[]'
test "$(stat -c %u:%g:%h /data/whitelist.json)" = 1000:1000:1
printf 'PLAYLAB_PRESEED_ROOT_PASS\\n'
"""
 # Second helper checks actual permissions as the exact unprivileged user.
 user_script="""set -euo pipefail
test "$(id -u)" = 1000; test "$(id -g)" = 1000
test -w /data; test -w /data/tlc-playlab-284-v1
test -r /data/whitelist.json; test -w /data/whitelist.json
test "$(cat /data/whitelist.json)" = '[]'
test "$(tr -d '[:space:]' </data/ops.json)" = '[]'
"""+verify_dest+"""
cd /data/tlc-playlab-284-v1
test ! -e .tlc-write-test-v5; test ! -L .tlc-write-test-v5
(set -o noclobber; : > .tlc-write-test-v5)
rm -- .tlc-write-test-v5
printf 'PLAYLAB_PRESEED_UID_PASS\\n'
"""
 base=['docker','run','--rm','--pull','never','--network','none','--read-only','--cap-drop','ALL',
       '--security-opt','no-new-privileges','--mount','type=volume,source='+PROJECT+'_playlab-data,target=/data']
 for root,script,marker_out in [(True,root_script,'PLAYLAB_PRESEED_ROOT_PASS'),(False,user_script,'PLAYLAB_PRESEED_UID_PASS')]:
  if root:
   mode=['--user','0:0','--cap-add','CHOWN','--cap-add','DAC_OVERRIDE','--cap-add','FOWNER',
     '--mount','type=bind,source='+str(dp)+',target=/fixture,readonly',
     '--mount','type=bind,source='+str(empty)+',target=/fixture-empty.json,readonly']
  else:
   mode=['--user','1000:1000']
  result=cmd([*base,*mode,'--entrypoint','/usr/bin/timeout',SERVER_IMAGE,'--kill-after=5s','45s','/bin/bash','-c',script],timeout=70,ok=False)
  if result.returncode!=0 or result.stdout.splitlines().count(marker_out)!=1:
   labels=re.findall(r'^PLAYLAB_PRESEED_REFUSED stage=(inputs|volume_guard|existing_fixture|fresh_fixture|fixture_verify|empty_whitelist)$',result.stdout,re.M)
   print('PLAYLAB_PRESEED_FAILURE phase='+(labels[-1] if labels else ('root_helper' if root else 'uid_helper')),flush=True)
   raise Refused('Préseed volume non attesté.')
  print(marker_out,flush=True)
 need(running_id() is None,'Serveur actif avant préseed terminé.')

def runtime_access(data):
 cid=running_id();need(cid is not None,'Instance non démarrée.')
 bindings=json.loads(cmd(['docker','inspect','--format','{{json .HostConfig.PortBindings}}',cid]).stdout)
 props=compose(['exec','-T','minecraft','sh','-c',
                'grep -qx "online-mode=true" /data/server.properties && grep -qx "white-list=true" /data/server.properties && grep -qx "enforce-whitelist=true" /data/server.properties'])
 need(props.returncode==0,'Contrôle des accès serveur non conforme.')
 # Read only whitelist JSON, never expose identities or raw contents in output.
 entries=json.loads(compose(['exec','-T','minecraft','cat','/data/whitelist.json']).stdout)
 need(isinstance(entries,list),'Whitelist serveur invalide.')
 if MODE=='smoke':
  need(not bindings and entries==[],'Smoke non clos ou whitelist non vide.')
  ops=json.loads(compose(['exec','-T','minecraft','cat','/data/ops.json']).stdout)
  need(ops==[],'Opérateurs non vides dans le smoke.')
  out=rcon('whitelist list')
  need(re.search(r'There are no whitelisted players|There are 0 whitelisted players',out),'Whitelist chargée non attestée vide.')
  print('PLAYLAB_SMOKE_ACCESS_EMPTY_PASS',flush=True)
 else:
  need(bindings=={'25565/tcp':[{'HostIp':'127.0.0.1','HostPort':str(PORT)}]},'Publication joueur inattendue.')
  names={entry.get('name','').lower() for entry in entries if isinstance(entry,dict)}
  expected={n.lower() for n in data['PLAYLAB_WHITELIST'].split(',')}
  need(len(entries)==len(expected) and names==expected,'Whitelist joueur non attestée.')
def core_runtime_pins():
 # Exact loaded pack inputs, no raw checksums/paths from the container in public output.
 manifest=json.loads((ROOT/'pack/core.index.json').read_text(encoding='utf-8'))
 need(manifest['dependencies']=={'minecraft':'1.21.1','neoforge':'21.1.268'} and len(manifest['files'])==3,'Manifeste Core inattendu.')
 expected={f['path'].split('/')[-1]:f for f in manifest['files']}
 need(len(expected)==3 and all(re.fullmatch(r'[A-Za-z0-9._+\-]+\.jar',name) for name in expected),'Fichiers Core inattendus.')
 out=compose(['exec','-T','minecraft','sh','-c','for f in /data/mods/*.jar; do test -f "$f" && test ! -L "$f" || exit 2; printf "%s\\n" "${f##*/}"; done']).stdout.splitlines()
 need(len(out)==3 and set(out)==set(expected),'Artefacts Core installés divergents.')
 for name,f in expected.items():
  path='/data/mods/'+name
  size=compose(['exec','-T','minecraft','stat','-c','%s',path]).stdout.strip()
  h1=compose(['exec','-T','minecraft','sha1sum',path]).stdout.split()
  h512=compose(['exec','-T','minecraft','sha512sum',path]).stdout.split()
  need(size==str(f['fileSize']) and len(h1)==2 and len(h512)==2 and h1[0]==f['hashes']['sha1'] and h512[0]==f['hashes']['sha512'],'Empreinte Core divergente.')
 print('PLAYLAB_CORE_PIN_PASS artifacts=3',flush=True)

def rcon(text,ok=True):
 p=compose(['exec','-T','minecraft','rcon-cli',text],timeout=30,ok=ok)
 return p.stdout.strip() if p.returncode==0 else ''
LOG_CATEGORIES={
 'pack_input_unreadable':rb'(?:/pack/tlc-lab-core\.mrpack[^\r\n]*(?:permission denied|accessdenied|not readable|cannot read|denied)|(?:permission denied|accessdenied|not readable)[^\r\n]*/pack/tlc-lab-core\.mrpack)',
 'datapack_permission':rb'(?:datapacks?[^\r\n]*(?:permission denied|read-only file system|accessdenied)|(?:permission denied|read-only file system|accessdenied)[^\r\n]*datapacks?)',
 'whitelist_permission':rb'(?:whitelist\.json[^\r\n]*(?:permission denied|read-only file system|accessdenied)|(?:permission denied|read-only file system|accessdenied)[^\r\n]*whitelist\.json)',
 'data_chown':rb'chown:[^\r\n]*(?:permission denied|read-only file system|operation not permitted)',
 'world_lock_permission':rb'(?:accessdeniedexception|permission denied|read-only file system)[^\r\n]*session\.lock|session\.lock[^\r\n]*(?:permission denied|accessdenied|read-only file system)',
 'world_path_permission':rb'(?:accessdeniedexception|permission denied|read-only file system)[^\r\n]*tlc-playlab-284-v1',
 'world_save_permission':rb'(?:accessdeniedexception|permission denied|read-only file system)[^\r\n]*(?:level\.dat|level\.dat_old)',
 'permission_other':rb'permission denied|accessdeniedexception|read-only file system',
 'modrinth_install':rb'failed to installmodrinth modpack|failed to install.{0,30}modrinth',
 'installer_fetch':rb'http(?:/[0-9.]+)?[ :]*(?:429|502|503|504)|unknownhostexception|connectexception|sockettimeoutexception|sslhandshakeexception|failed to download',
 'eula':rb'please accept the minecraft eula',
 'oom':rb'outofmemoryerror|cannot allocate memory|unable to create native thread',
 'datapack_parse':rb'failed to load datapacks|failed to (?:parse|load) function|couldn.t load tag|error loading registry',
 'server_done':rb'done \([0-9.,]+s\)! for help',
 'rcon_started':rb'rcon running on|rcon listener started|thread rcon listener started',
 'server_crash':rb'encountered an unexpected exception|failed to start the minecraft server|crash report',
}
LAST_RCON='not_probed'
def inspect_lab_state():
 # Never return container names/IDs/errors/health log output to the user.
 p=compose(['ps','-a','-q','minecraft'],timeout=10,ok=False)
 if p.returncode!=0:return None,{'status':'inspect_unavailable','health':'unknown','exit':-1,'oom':0}
 ids=p.stdout.split()
 if len(ids)!=1 or not re.fullmatch('[a-f0-9]{12,64}',ids[0]):
  return None,{'status':'absent' if not ids else 'ambiguous','health':'unknown','exit':-1,'oom':0}
 cid=ids[0]
 p=cmd(['docker','inspect','--format','{{json .State}}',cid],timeout=10,ok=False)
 if p.returncode!=0 or len(p.stdout)>65536:
  return cid,{'status':'inspect_unavailable','health':'unknown','exit':-1,'oom':0}
 try:
  d=json.loads(p.stdout);status=d.get('Status');h=d.get('Health',{}).get('Status','none');e=d.get('ExitCode')
  return cid,{'status':status if status in ('created','running','paused','restarting','removing','exited','dead') else 'unknown',
    'health':h if h in ('none','starting','healthy','unhealthy') else 'unknown',
    'exit':e if type(e) is int and 0<=e<=255 else -1,'oom':int(d.get('OOMKilled') is True)}
 except Exception:return cid,{'status':'inspect_unavailable','health':'unknown','exit':-1,'oom':0}

def bounded_docker_logs(cid):
 # Read at most 256 KiB from at most 120 tail lines; no raw output or artifact.
 cap=256<<10;chunks=[]
 proc=subprocess.Popen(['docker','logs','--tail','120',cid],cwd=ROOT,
                       stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
 def read_tail():
  try:chunks.append(proc.stdout.read(cap+1))
  except OSError:pass
 t=threading.Thread(target=read_tail,daemon=True);t.start();t.join(8)
 truncated=t.is_alive() or not chunks or len(chunks[0])>cap
 try:
  if proc.poll() is None:proc.kill()
  proc.wait(timeout=2)
 except (OSError,subprocess.TimeoutExpired):truncated=True
 t.join(2)
 if proc.stdout is not None and not t.is_alive():proc.stdout.close()
 return (chunks[0][:cap] if chunks else b''),truncated

def boot_diagnostics():
 # Diagnostic failure may never mask the original failure or reveal text.
 try:
  cid,s=inspect_lab_state()
  print(f"PLAYLAB_BOOT_STATE status={s['status']} health={s['health']} exit={s['exit']} oom={s['oom']} rcon={LAST_RCON}",flush=True)
  if cid is None:return
  raw,truncated=bounded_docker_logs(cid)
  labels=[k for k,pattern in LOG_CATEGORIES.items() if re.search(pattern,raw,re.I)]
  print('PLAYLAB_BOOT_LOG_CATEGORIES categories='+(','.join(labels) if labels else 'unclassified')
        +' truncated='+str(int(truncated)),flush=True)
 except Exception:print('PLAYLAB_BOOT_DIAGNOSTIC_UNAVAILABLE',flush=True)

def probe_rcon():
 p=compose(['exec','-T','minecraft','rcon-cli','list'],timeout=15,ok=False)
 raw=(p.stdout+' '+p.stderr)[:8192].lower()
 if p.returncode==0 and re.search(r'There are \d+ of a max of \d+ players online',p.stdout):return 'ready'
 if re.search(r'authentication|invalid password|auth failed|bad password',raw):return 'auth_failed'
 if re.search(r'connection refused|connect:|not running|no such container|timed out',raw):return 'not_listening'
 return 'unexpected_response' if p.returncode==0 else 'command_failed'

def wait_ready():
 global LAST_RCON
 LAST_RCON='not_probed';deadline=time.monotonic()+360
 while time.monotonic()<deadline:
  try:
   _,state=inspect_lab_state()
   if state['status'] in ('exited','dead','absent','ambiguous'):
    break
   LAST_RCON=probe_rcon()
   if LAST_RCON=='ready':return
  except (Refused,subprocess.TimeoutExpired):LAST_RCON='probe_failed'
  time.sleep(3)
 boot_diagnostics()
 raise Refused('Serveur non prêt; état et catégories diagnostics disponibles.')
def zero_players():
 need(re.search(r'There are 0 of a max of \d+ players online',rcon('list')),'Essai serveur réservé au laboratoire sans joueur.')
def installed():
 text=rcon('data get storage tlc_playlab:state',False)
 return re.search(r'\binstalled: 1b\b',text) is not None and re.search(r'\bversion: 1\b',text) is not None
def install():
 zero_players()
 if installed():return
 rcon('execute in minecraft:overworld run function tlc_playlab:install')
 deadline=time.monotonic()+30
 while time.monotonic()<deadline:
  if installed():return
  time.sleep(1)
 raise Refused('Installation non attestée; inspecter les logs et conserver le monde. Aucun effacement automatique.')
def read_score(key):
 # Only fixed fake-player keys from this synthetic objective.
 need(re.fullmatch(r'[a-z_]{1,24}',key),'Témoin invalide.')
 output=rcon(f'scoreboard players get #{key} tlc_lab')
 m=re.search(r'#'+key+r' has (-?\d+) \[tlc_lab\]',output)
 need(m is not None,'Témoin serveur non lisible.')
 return int(m.group(1))

def decode_spawn(raw):
 # Bounded parser for official level.dat NBT; expose only spawn and its persisted radius.
 need(len(raw)<=1<<20,'Taille level.dat inattendue.')
 with gzip.GzipFile(fileobj=io.BytesIO(raw)) as z:data=z.read((8<<20)+1)
 need(len(data)<=8<<20,'NBT trop volumineux.')
 f=io.BytesIO(data);out={};budget=200000;rules_seen=False;radius=[]
 def take(n):
  need(0<=n<=8<<20,'Longueur NBT invalide.')
  b=f.read(n);need(len(b)==n,'NBT tronqué.');return b
 def integer(n,signed=False):return int.from_bytes(take(n),'big',signed=signed)
 def text():return take(integer(2))
 def skip(t,depth,root=False,capture=False,capture_rules=False):
  nonlocal budget,rules_seen
  budget-=1;need(depth<=64 and budget>=0,'Limite NBT.')
  if t in (1,2,3,4,5,6):take({1:1,2:2,3:4,4:8,5:4,6:8}[t])
  elif t in (7,11,12):
   n=integer(4,True);need(n>=0,'Tableau NBT invalide.');take(n*{7:1,11:4,12:8}[t])
  elif t==8:text()
  elif t==9:
   subtype=integer(1);n=integer(4,True)
   need(0<=n<=200000 and (subtype in range(1,13) or subtype==0 and n==0),'Liste NBT invalide.')
   for _ in range(n):skip(subtype,depth+1)
  elif t==10:
   while True:
    subtype=integer(1)
    if subtype==0:break
    name=text()
    if root and name==b'Data':
     need(subtype==10 and not out,'Compound Data invalide.');skip(subtype,depth+1,capture=True)
    elif capture and name in (b'SpawnX',b'SpawnY',b'SpawnZ'):
     need(subtype==3 and name not in out,'Champ spawn invalide.');out[name]=integer(4,True)
    elif capture and name==b'GameRules':
     need(subtype==10 and not rules_seen,'Compound GameRules invalide.');rules_seen=True
     skip(subtype,depth+1,capture_rules=True)
    elif capture_rules and name==b'spawnRadius':
     # Vanilla GameRules.createTag serializes IntegerValue.toString via putString.
     need(subtype==8 and not radius,'Champ spawnRadius invalide.')
     raw_radius=text();need(re.fullmatch(rb'(?:0|-?[1-9][0-9]{0,9})',raw_radius),'Rayon NBT non canonique.')
     n=int(raw_radius);need(-2147483648<=n<=2147483647,'Rayon NBT hors limites.');radius.append(n)
    else:skip(subtype,depth+1)
  else:raise Refused('Type NBT invalide.')
 need(integer(1)==10,'Racine NBT invalide.');text();skip(10,0,root=True)
 need(f.read(1)==b'' and set(out)=={b'SpawnX',b'SpawnY',b'SpawnZ'},'Spawn non attesté.')
 return tuple(out[k] for k in (b'SpawnX',b'SpawnY',b'SpawnZ')),radius[0] if radius else None

def saved_spawn():
 global STAGE
 STAGE='hub_spawn_save'
 # save-all flush runs only on the dedicated lab during playerless smoke.
 need('Saved the game' in rcon('save-all flush'),'Sauvegarde du spawn non attestée.')
 print('PLAYLAB_SPAWN_SAVE_PASS',flush=True)
 STAGE='hub_spawn_read'
 env={k:v for k,v in os.environ.items() if k not in ('PLAYLAB_WHITELIST','PLAYLAB_RCON_PASSWORD','COMPOSE_PROJECT_NAME','COMPOSE_FILE','COMPOSE_PROFILES','COMPOSE_ENV_FILES')}
 q=subprocess.run(['docker','compose','-p',PROJECT,'--project-directory',str(HERE),
   '-f',str(HERE/('compose.player.yaml' if MODE=='player' else 'compose.yaml')),'--env-file',str(ENVFILE),
   'exec','-T','minecraft','head','-c','1048577','/data/tlc-playlab-284-v1/level.dat'],
   cwd=ROOT,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=30,env=env)
 need(q.returncode==0,'Lecture du spawn non attestée.')
 STAGE='hub_spawn_nbt';return decode_spawn(q.stdout)

def chunk_nbt_signs(data,cx,cz,wanted):
 need(len(data)<=8<<20,'Chunk NBT trop volumineux.')
 f=io.BytesIO(data);budget=250000;out={};coords={};seen_entities=False
 def take(n):
  need(0<=n<=8<<20,'Longueur chunk NBT invalide.')
  b=f.read(n);need(len(b)==n,'Chunk NBT tronqué.');return b
 def integer(n,signed=False):return int.from_bytes(take(n),'big',signed=signed)
 def text():return take(integer(2))
 def step(depth):
  nonlocal budget
  budget-=1;need(depth<=64 and budget>=0,'Limite chunk NBT.')
 def skip(t,depth):
  step(depth)
  if t in (1,2,3,4,5,6):take({1:1,2:2,3:4,4:8,5:4,6:8}[t])
  elif t in (7,11,12):
   n=integer(4,True);need(n>=0,'Tableau chunk invalide.');take(n*{7:1,11:4,12:8}[t])
  elif t==8:text()
  elif t==9:
   subtype=integer(1);n=integer(4,True)
   need(0<=n<=250000 and (subtype in range(1,13) or subtype==0 and n==0),'Liste chunk invalide.')
   for _ in range(n):skip(subtype,depth+1)
  elif t==10:
   while True:
    subtype=integer(1)
    if subtype==0:break
    text();skip(subtype,depth+1)
  else:raise Refused('Type chunk NBT invalide.')
 def literal_component(t,depth):
  step(depth)
  if t==8:
   b=text();need(len(b)<=2048,'Composant panneau trop grand.')
   s=b.decode('utf-8')
   if s.startswith(('"','{','[')):
    obj=json.loads(s)
    need(isinstance(obj,str) or isinstance(obj,dict) and set(obj)=={'text'} and isinstance(obj['text'],str),'Composant JSON non littéral.')
    return obj if isinstance(obj,str) else obj['text']
   return s
  if t==10:
   subtype=integer(1);need(subtype==8 and text()==b'text','Composant NBT non littéral.')
   value=text();need(len(value)<=2048 and integer(1)==0,'Composant NBT inattendu.')
   return value.decode('utf-8')
  raise Refused('Type composant panneau inattendu.')
 def front_text(depth):
  step(depth);lines=None
  while True:
   t=integer(1)
   if t==0:break
   key=text()
   if key==b'messages':
    need(t==9 and lines is None,'Liste messages invalide.')
    subtype=integer(1);n=integer(4,True)
    need(subtype in (8,10) and n==4,'Messages panneau non attestés.')
    lines=[literal_component(subtype,depth+1) for _ in range(n)]
   else:skip(t,depth+1)
  return lines
 def entity(depth):
  step(depth);fields={};lines=None;front_seen=False
  while True:
   t=integer(1)
   if t==0:break
   key=text()
   if key in (b'x',b'y',b'z'):
    need(t==3 and key not in fields,'Coordonnée entité dupliquée/invalide.');fields[key]=integer(4,True)
   elif key==b'id':
    need(t==8 and key not in fields,'Id entité invalide.');fields[key]=text()
   elif key==b'front_text':
    need(t==10 and not front_seen,'Front text invalide.');front_seen=True;lines=front_text(depth+1)
   else:skip(t,depth+1)
  if all(k in fields for k in (b'x',b'y',b'z')):
   pos=tuple(fields[k] for k in (b'x',b'y',b'z'))
   if pos in wanted:
    need(fields.get(b'id')==b'minecraft:sign' and lines is not None and pos not in out,'Panneau NBT absent/dupliqué.')
    out[pos]=lines
 need(integer(1)==10,'Racine chunk NBT invalide.');text()
 while True:
  t=integer(1)
  if t==0:break
  key=text()
  if key in (b'xPos',b'zPos',b'DataVersion'):
   need(t==3 and key not in coords,'Métadonnée chunk invalide.');coords[key]=integer(4,True)
  elif key==b'block_entities':
   need(t==9 and not seen_entities,'Entités chunk invalides.');seen_entities=True
   subtype=integer(1);count=integer(4,True)
   need(subtype==10 and 0<=count<=4096,'Nombre/forme entités chunk invalide.')
   for _ in range(count):entity(1)
  else:skip(t,1)
 need(f.read(1)==b'' and coords.get(b'xPos')==cx and coords.get(b'zPos')==cz
      and coords.get(b'DataVersion')==3955 and seen_entities,'Identité chunk divergente.')
 need(set(out)==set(wanted),'Panneaux NBT absents.')
 return out

def chunk_location(header,file_size,cx,cz):
 need(len(header)==4096 and 8192<=file_size<=64<<20,'Région Anvil invalide.')
 index=(cx%32)+(cz%32)*32
 slots=[]
 for i in range(1024):
  n=int.from_bytes(header[i*4:(i+1)*4],'big')
  if n==0:continue
  start,count=n>>8,n&255
  need(start>=2 and 1<=count<=255 and start*4096+5<=file_size and start+count<=(file_size+4095)//4096,'Secteurs invalides.')
  slots.append((start,start+count,i))
 slots.sort()
 need(all(left[1]<=right[0] for left,right in zip(slots,slots[1:])),'Chevauchement.')
 match=[(start,end-start) for start,end,i in slots if i==index]
 need(len(match)==1,'Chunk cible absent.');return match[0]

def unpack_chunk(sectors):
 need(6<=len(sectors)<=255*4096,'Taille secteurs chunk invalide.')
 n=int.from_bytes(sectors[:4],'big')
 need(2<=n<=len(sectors)-4,'Longueur chunk invalide.')
 kind=sectors[4];payload=sectors[5:4+n]
 need(kind in (1,2,3),'Compression chunk non prise en charge.')
 if kind==3:
  need(len(payload)<=8<<20,'Chunk brut trop volumineux.');return payload
 d=zlib.decompressobj(31 if kind==1 else 15)
 out=d.decompress(payload,(8<<20)+1)
 need(len(out)<=8<<20 and d.eof and not d.unused_data and not d.unconsumed_tail,'Décompression invalide.')
 return out

def region_read(path,skip,count,expected=None):
 need(path in ('/data/tlc-playlab-284-v1/region/r.0.-1.mca','/data/tlc-playlab-284-v1/region/r.0.0.mca')
      and 0<=skip<16384 and 1<=count<=255,'Région refusée.')
 if expected is None:expected=count*4096
 need((count-1)*4096<expected<=count*4096,'Étendue région invalide.')
 env={k:v for k,v in os.environ.items() if k not in ('PLAYLAB_WHITELIST','PLAYLAB_RCON_PASSWORD','COMPOSE_PROJECT_NAME','COMPOSE_FILE','COMPOSE_PROFILES','COMPOSE_ENV_FILES')}
 q=subprocess.run(['docker','compose','-p',PROJECT,'--project-directory',str(HERE),
   '-f',str(HERE/('compose.player.yaml' if MODE=='player' else 'compose.yaml')),'--env-file',str(ENVFILE),
   'exec','-T','minecraft','dd','if='+path,'bs=4096','skip='+str(skip),'count='+str(count)],
   cwd=ROOT,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=30,env=env)
 need(q.returncode==0 and len(q.stdout)==expected,'Lecture région incomplète.')
 return q.stdout

def saved_signs():
 global STAGE
 targets={(5,71,-1),(0,71,-3),(96,71,5),(104,71,4),(94,71,7),(110,71,7)}
 chunks={}
 for pos in targets:chunks.setdefault((pos[0]//16,pos[2]//16),set()).add(pos)
 need(set(chunks)=={(0,-1),(5,0),(6,0)},'Chunks panneaux inattendus.')
 out={}
 for cx,cz in sorted(chunks):
  STAGE='hub_sign_region' if cz==-1 else 'station_sign_region'
  region=f'/data/tlc-playlab-284-v1/region/r.{cx//32}.{cz//32}.mca'
  size=compose(['exec','-T','minecraft','stat','-c','%s',region]).stdout.strip()
  need(re.fullmatch(r'[0-9]{1,9}',size),'Taille région illisible.')
  off,count=chunk_location(region_read(region,0,1),int(size),cx,cz)
  STAGE='hub_sign_chunk_nbt' if cz==-1 else 'station_sign_chunk_nbt'
  signs=chunk_nbt_signs(unpack_chunk(region_read(region,off,count,min(count*4096,int(size)-off*4096))),cx,cz,chunks[(cx,cz)])
  need(not set(out)&set(signs),'Panneau chunk dupliqué.');out.update(signs)
  print(f'PLAYLAB_SIGN_CHUNK_PASS x={cx} z={cz} count={len(signs)}',flush=True)
 need(set(out)==targets,'Panneaux sauvegardés non attestés.')
 return out

def verify_layout():
 global STAGE
 STAGE='hub_layout_init';zero_players()
 # Force fresh witness creation; a failed datapack call cannot inherit an old PASS.
 for key in ('hub_layout','station_layout'):
  rcon(f'scoreboard players set #{key} tlc_lab -1')
  need(read_score(key)==-1,'Témoin non réinitialisé.')
 STAGE='hub_layout_function'
 rcon('execute in minecraft:overworld run function tlc_playlab:smoke_layout')
 STAGE='hub_layout_score'
 actual=read_score('hub_layout');print(f'PLAYLAB_LAYOUT_SCORE kind=hub actual={actual} expected={HUB_LAYOUT_COUNT}',flush=True)
 need(actual==HUB_LAYOUT_COUNT,'Géométrie hub non attestée.')
 spawn,radius=saved_spawn();print(f'PLAYLAB_SPAWN_COORDS x={spawn[0]} y={spawn[1]} z={spawn[2]}',flush=True)
 need(spawn==(0,71,0),'Spawn réel divergent.')
 STAGE='hub_spawn_radius'
 need(radius is not None,'Rayon spawn NBT absent.')
 print(f'PLAYLAB_SPAWN_RADIUS actual={radius} expected=0 source=level_dat',flush=True)
 need(radius==0,'Rayon spawn divergent.')
 signs={
  'hub_sign_1':('5 71 -1',['ATELIER CREATE','Transmission','Marche sur or','pour entrer']),
  'hub_sign_2':('0 71 -3',['TLC LAB v1','Sans campagne','Stations prêtes','selon catalogue']),
  'station_sign_1':('96 71 5',['TRANSMISSION','Observe la roue','Actionne le','levier deux fois']),
  'station_sign_2':('104 71 4',['Roue en amont','Toujours active','Sortie stop puis','redémarre']),
  'station_sign_3':('94 71 7',['HUB','Marche sur or','pour revenir','']),
  'station_sign_4':('110 71 7',['RESET ATELIER','Marche sur rouge','Remet en état','cette station']),
 }
 persisted=saved_signs()
 def check_sign(label):
  global STAGE
  pos,expected=signs[label];actual=persisted[tuple(map(int,pos.split()))];STAGE=label+'_text'
  print(f'PLAYLAB_SIGN_COMPONENT_COUNT sign={label} count={len(actual)} source=region',flush=True)
  matched=sum(a==b for a,b in zip(actual,expected))
  print(f'PLAYLAB_SIGN_MATCH sign={label} matched={matched} expected=4',flush=True)
  need(matched==4,'Texte panneau divergent.')
 for label in ('hub_sign_1','hub_sign_2'):check_sign(label)
 print('PLAYLAB_HUB_LAYOUT_PASS spawn=1 hub_pad=1 hub_signs=2',flush=True)
 STAGE='station_layout_score'
 actual=read_score('station_layout');print(f'PLAYLAB_LAYOUT_SCORE kind=station actual={actual} expected={STATION_LAYOUT_COUNT}',flush=True)
 need(actual==STATION_LAYOUT_COUNT,'Géométrie station non attestée.')
 for label in ('station_sign_1','station_sign_2','station_sign_3','station_sign_4'):check_sign(label)
 print('PLAYLAB_STATION_LAYOUT_PASS layout_checks='+str(STATION_LAYOUT_COUNT)+' return_pad=1 reset_pad=1 signs=4',flush=True)

def assert_block(pos,state):
 rcon('scoreboard players set #block_probe tlc_lab 0')
 need(read_score('block_probe')==0,'Bloc témoin non réinitialisé.')
 rcon('execute in minecraft:overworld if block '+pos+' '+state+' run scoreboard players set #block_probe tlc_lab 1')
 need(read_score('block_probe')==1,'Bloc témoin divergent.')

def reset_footprint():
 global STAGE
 STAGE='reset_footprint'
 # Independent hub sentinel must survive, independent station sentinel must vanish.
 zero_players()
 hub='-4 70 0';station='98 70 7'
 assert_block(hub,'minecraft:smooth_stone');assert_block(station,'minecraft:smooth_stone')
 try:
  rcon('execute in minecraft:overworld run setblock '+hub+' minecraft:lapis_block')
  rcon('execute in minecraft:overworld run setblock '+station+' minecraft:obsidian')
  assert_block(hub,'minecraft:lapis_block');assert_block(station,'minecraft:obsidian')
  reset()
  assert_block(hub,'minecraft:lapis_block');assert_block(station,'minecraft:smooth_stone')
 finally:
  zero_players()
  rcon('execute in minecraft:overworld run setblock '+hub+' minecraft:smooth_stone')
  reset()
 assert_block(hub,'minecraft:smooth_stone');assert_block(station,'minecraft:smooth_stone')
 verify_layout()
 print('PLAYLAB_RESET_FOOTPRINT_PASS hub_sentinel_preserved=1 station_sentinel_restored=1 pad_travel_tested=0',flush=True)

def measure():
 rcon('execute in minecraft:overworld run function tlc_playlab:smoke')
 res={}
 for key in ('wheel','flow','upstream','downstream','clutchoff','clutchon'):
  output=rcon(f'scoreboard players get #{key} tlc_lab')
  m=re.search(r'#'+key+r' has (-?\d+) \[tlc_lab\]',output)
  need(m is not None,'Témoin mécanique non lisible.')
  res[key]=int(m.group(1))
 return res
def witness(want_on):
 deadline=time.monotonic()+25;last=None
 while time.monotonic()<deadline:
  d=measure();last=d
  if d['wheel']==1 and abs(d['flow'])>=1 and abs(d['upstream'])>0:
   if want_on and d['clutchoff']==1 and d['downstream']==d['upstream']:
    print('PLAYLAB_TRANSMISSION_ACTIVE_PASS',flush=True);return
   if not want_on and d['clutchon']==1 and d['downstream']==0:
    print('PLAYLAB_TRANSMISSION_STOP_PASS',flush=True);return
  time.sleep(1)
 print('PLAYLAB_WITNESS_REFUSED expected='+('active' if want_on else 'stop'),flush=True)
 keys=('wheel','flow','upstream','downstream','clutchoff','clutchon')
 if last is not None and set(last)==set(keys) and all(type(last[k]) is int and -2147483648<=last[k]<=2147483647 for k in keys):
  print('PLAYLAB_WITNESS_LAST '+ ' '.join(f'{k}={last[k]}' for k in keys),flush=True)
 else:print('PLAYLAB_WITNESS_LAST unavailable=1',flush=True)
 raise Refused('Transmission non attestée dans l’état attendu.')
def reset():
 rcon('execute in minecraft:overworld run function tlc_playlab:reset_station')
def smoke():
 global STAGE
 STAGE='initial_reset';zero_players()
 # Restore known baseline before and after the synthetic direct signal stimulus.
 reset();verify_layout();reset_footprint()
 source='102 73 0'
 lever='minecraft:lever[face=floor,facing=north,powered=false]'
 try:
  STAGE='transmission_active';witness(True)
  zero_players()
  STAGE='redstone_source_initial'
  assert_block(source,'minecraft:air')
  assert_block('102 73 1',lever)
  STAGE='redstone_source_on'
  # Synthetic direct signal on the clutch's top face, NOT a player lever click.
  rcon('execute in minecraft:overworld run setblock '+source+' minecraft:redstone_block')
  assert_block(source,'minecraft:redstone_block')
  assert_block('102 73 1',lever)
  print('PLAYLAB_DIRECT_SIGNAL_SOURCE_PASS powered=1 lever_powered=0',flush=True)
  STAGE='transmission_stop';witness(False)
  zero_players()
  STAGE='redstone_source_off'
  rcon('execute in minecraft:overworld run setblock '+source+' minecraft:air')
  assert_block(source,'minecraft:air')
  assert_block('102 73 1',lever)
  print('PLAYLAB_DIRECT_SIGNAL_SOURCE_PASS powered=0 lever_powered=0',flush=True)
  STAGE='transmission_resume';witness(True)
 finally:
  zero_players();reset()
 STAGE='transmission_reset'
 assert_block(source,'minecraft:air')
 assert_block('102 73 1',lever)
 witness(True)
 print('PASS serveur : roue, transmission, arrêt/reprise par source redstone directe, puis reset. Aucun clic levier ni joueur testé.')
def stop_checked():
 result=compose(['stop'],timeout=120,ok=False)
 need(result.returncode==0 and running_id() is None,'Arrêt non confirmé; vérifier Docker local.')
 print('PLAYLAB_STOP_PASS',flush=True)

def guarded_existing_stop():
 # An already-open player instance is left untouched if anyone is connected
 # or if its RCON state cannot be verified.
 if running_id() is not None:
  zero_players()
  stop_checked()

def main():
 global MODE,STAGE
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('action',choices=['start','smoke','reset','stop','status'])
 p.add_argument('--whitelist',help='Premier lancement seulement : 1 à 4 pseudos séparés par des virgules.')
 p.add_argument('--ci',action='store_true',help='Smoke hébergé uniquement, aucune identité joueur ni port publié.')
 args=p.parse_args()
 need(not args.ci or (args.action=='smoke' and args.whitelist is None and os.environ.get('GITHUB_ACTIONS')=='true'
      and os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted'
      and os.environ.get('GITHUB_REPOSITORY')=='Braoux/Minecraft---The-Lost-Civilization'
      and os.environ.get('GITHUB_REF')=='refs/heads/ci/284-playlab-smoke-v8-once'
      and os.environ.get('GITHUB_RUN_ATTEMPT')=='1'),'Mode CI non autorisé.')
 local_docker();data=configure(args.whitelist,args.ci)
 if args.action in ('start','smoke'):
  # Reference-only deterministic archive. Neither alpha nor experimental mods.
  STAGE='pack_build';readonly_public_input(ROOT/'pack/build.py',PACK_BUILD_SHA256);readonly_public_input(ROOT/'pack/core.index.json',CORE_INDEX_SHA256)
  cmd([sys.executable,str(ROOT/'pack/build.py'),'--out',str(ROOT/'dist')],timeout=30)
  STAGE='public_inputs';prepare_public_inputs()
  STAGE='compose_config';MODE='smoke';validate(data)
  if args.action=='start':
   MODE='player';validate(data);MODE='smoke'
  print('PLAYLAB_CONFIG_PASS',flush=True)
  STAGE='existing_stop';guarded_existing_stop()
  # After this point, any failure must stop the exact project, preserving its volume.
  finished=False
  try:
   print('Qualification du laboratoire sans port ni joueur.',flush=True)
   STAGE='preseed';seed_volume()
   STAGE='smoke_up';compose(['up','-d','--force-recreate'],timeout=600);print('PLAYLAB_UP_PASS mode=smoke',flush=True)
   STAGE='smoke_ready';wait_ready();print('PLAYLAB_READY_PASS mode=smoke',flush=True)
   STAGE='smoke_access';runtime_access(data);zero_players();print('PLAYLAB_ACCESS_PASS mode=smoke',flush=True)
   STAGE='core_pin';core_runtime_pins()
   STAGE='install';install();print('PLAYLAB_INSTALL_PASS',flush=True)
   smoke();STAGE='final_access';zero_players();runtime_access(data)
   STAGE='smoke_stop';stop_checked()
   if args.action=='smoke':
    print('PLAYLAB_SMOKE_COMPLETE stopped=1 player_mode=0',flush=True);finished=True;return
   MODE='player'
   # Only reached after a verified success and confirmed stopped smoke instance.
   STAGE='player_up';compose(['up','-d','--force-recreate'],timeout=600);print('PLAYLAB_UP_PASS mode=player',flush=True)
   STAGE='player_ready';wait_ready();need(installed(),'Installation perdue au changement de mode.');print('PLAYLAB_READY_PASS mode=player',flush=True)
   STAGE='player_access';runtime_access(data);print('PLAYLAB_ACCESS_PASS mode=player',flush=True)
   STAGE='player_core_pin';core_runtime_pins()
   print('Préqualification serveur OK. Client Prism : dist/tlc-lab-core.mrpack, Java 21; serveur 127.0.0.1:25576.')
   finished=True
  finally:
   if not finished:
    if STAGE in ('smoke_up','player_up'):boot_diagnostics()
    try:stop_checked()
    except Exception:
     STAGE='cleanup_stop';raise
 elif args.action=='reset':
  STAGE='player_reset';MODE='player';validate(data);need(installed(),'Laboratoire non installé.');reset();print('Reset station demandé, autres mondes intacts.')
 elif args.action=='stop':
  STAGE='stop';MODE='smoke';validate(data);stop_checked();print('Laboratoire arrêté, volume conservé.')
 else:
  STAGE='status';MODE='smoke';validate(data)
  print('Serveur de laboratoire joignable.' if 'players online' in rcon('list',False) else 'Serveur de laboratoire non prêt.')
if __name__=='__main__':
 try:main()
 except Refused as exc:
  print('PLAYLAB_REFUSED stage='+STAGE,file=sys.stderr,flush=True)
  print(str(exc),file=sys.stderr,flush=True)
  raise SystemExit(2)
 except (OSError,ValueError,TypeError,KeyError,subprocess.SubprocessError,RecursionError):
  print('PLAYLAB_REFUSED stage='+STAGE,file=sys.stderr,flush=True)
  hints={'docker_environment':'Vérifiez que Docker Desktop utilise le moteur local.',
         'docker_context':'Ouvrez Docker Desktop et attendez son démarrage.',
         'docker_version':'Vérifiez que le moteur Docker Desktop est actif et à jour.',
         'local_config_create':'Impossible de créer la configuration locale. Extrayez tout le ZIP dans un dossier local accessible.',
         'local_config_read':'La configuration locale est inaccessible ou non confirmée. Ne la supprimez pas ; extrayez le ZIP dans un dossier local.',
         'local_config_validate':'La configuration locale est invalide. Conservez-la ; contactez le support.'}
  print(hints.get(STAGE,'Opération non confirmée. Consultez le guide ; aucun effacement automatique.'),file=sys.stderr,flush=True)
  raise SystemExit(2)
