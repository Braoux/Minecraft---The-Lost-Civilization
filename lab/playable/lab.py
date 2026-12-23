#!/usr/bin/env python3
"""Dedicated TLC Playlab control; never target another Compose project/world."""
import argparse, json, os, re, secrets, stat, subprocess, sys, time
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
ENVFILE=HERE/'.env'
PROJECT='tlc-playlab-284'
PORT=25576
SERVER_IMAGE='docker.io/itzg/minecraft-server:2026.12.0-java21@sha256:b3f2444c7103216e6786d4bc4803881263e56a6820e2177db903fd2d7425a456'
class Refused(RuntimeError):pass
def need(v,msg):
 if not v:raise Refused(msg)
def cmd(args,timeout=60,ok=True,env=None):
 p=subprocess.run(args,cwd=ROOT,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                  text=True,timeout=timeout,env=env)
 if ok:need(p.returncode==0,'Commande en échec; consulter les logs locaux.')
 return p
def local_docker():
 need(not os.environ.get('DOCKER_HOST'),'DOCKER_HOST hérité : refus du moteur distant.')
 endpoint=json.loads(cmd(['docker','context','inspect','--format','{{json .Endpoints.docker.Host}}']).stdout)
 need(isinstance(endpoint,str) and (endpoint.startswith('unix://') or endpoint.startswith('npipe:////./pipe/')),
      'Contexte Docker non local : refus.')
 ver=cmd(['docker','version','--format','{{.Server.Version}}']).stdout.strip()
 m=re.match(r'^(\d+)\.(\d+)\.(\d+)',ver)
 need(m and tuple(map(int,m.groups()))>=(28,0,0),'Docker Engine 28.0.0 minimum.')
def identities(raw,allow_empty=False):
 if raw=='' and allow_empty:return ''
 names=raw.split(',')
 need(1<=len(names)<=4 and all(re.fullmatch(r'[A-Za-z0-9_]{3,16}',n) for n in names)
      and len({n.lower() for n in names})==len(names),'Pseudos Minecraft Java invalides ou dupliqués.')
 return raw
def configure(whitelist,ci=False):
 if not ENVFILE.exists():
  need(ci or whitelist is not None,'Premier lancement : --whitelist Pseudo[,AutrePseudo].')
  raw='' if ci else identities(whitelist)
  flags=os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,'O_NOFOLLOW',0)
  fd=os.open(ENVFILE,flags,0o600)
  with os.fdopen(fd,'w',encoding='ascii') as f:
   f.write('PLAYLAB_WHITELIST='+raw+'\nPLAYLAB_RCON_PASSWORD='+secrets.token_hex(24)+'\n')
 st=ENVFILE.lstat()
 need(stat.S_ISREG(st.st_mode) and st.st_size<=2048,'Configuration locale invalide.')
 if os.name!='nt':
  need(st.st_uid==os.getuid() and stat.S_IMODE(st.st_mode)&0o077==0,'Configuration POSIX non privée; permissions refusées.')
 fd=os.open(ENVFILE,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0))
 with os.fdopen(fd,'r',encoding='ascii') as f:
  st2=os.fstat(f.fileno())
  need((st.st_dev,st.st_ino)==(st2.st_dev,st2.st_ino),'Configuration remplacée pendant lecture.')
  data=dict(line.split('=',1) for line in f.read(2048).splitlines())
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
 expected={'/data','/pack/tlc-lab-core.mrpack','/data/tlc-playlab-284-v1/datapacks/tlc_playlab'}
 if MODE=='smoke':expected.add('/data/whitelist.json')
 need(set(vols)==expected,'Montages inattendus.')
 need(vols['/data']['type']=='volume' and vols['/data']['source']=='playlab-data'
      and d['volumes']['playlab-data']['name']==PROJECT+'_playlab-data','Volume non dédié.')
 need(all(vols[k]['type']=='bind' and vols[k].get('read_only') is True for k in vols if k!='/data'),'Entrées non protégées.')
 need(Path(vols['/pack/tlc-lab-core.mrpack']['source']).resolve()==(ROOT/'dist/tlc-lab-core.mrpack').resolve()
      and Path(vols['/data/tlc-playlab-284-v1/datapacks/tlc_playlab']['source']).resolve()==(HERE/'datapack').resolve(),'Sources de montage inattendues.')
 if MODE=='smoke':
  p=HERE/'empty-whitelist.json'
  need(p.is_file() and not p.is_symlink() and p.read_bytes()==b'[]\n'
       and Path(vols['/data/whitelist.json']['source']).resolve()==p.resolve(),'Whitelist vide non conforme.')
 # If preexisting, require this specific Compose project's own volume label.
 v=cmd(['docker','volume','inspect',PROJECT+'_playlab-data'],ok=False)
 if v.returncode==0:
  attrs=json.loads(v.stdout)
  need(len(attrs)==1 and attrs[0].get('Labels',{}).get('com.docker.compose.project')==PROJECT
       and attrs[0].get('Labels',{}).get('com.docker.compose.volume')=='playlab-data','Volume préexistant non identifié.')

def running_id():
 p=compose(['ps','--status','running','-q','minecraft'],ok=False)
 need(p.returncode==0,'État Docker non lisible.')
 ids=p.stdout.split()
 need(len(ids)<=1 and all(re.fullmatch('[a-f0-9]{12,64}',i) for i in ids),'Instance dédiée ambiguë.')
 return ids[0] if ids else None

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
def wait_ready():
 deadline=time.monotonic()+360
 while time.monotonic()<deadline:
  try:
   if re.search(r'There are \d+ of a max of \d+ players online',rcon('list',False)):return
  except (Refused,subprocess.TimeoutExpired):pass
  time.sleep(3)
 raise Refused('Serveur non prêt après 6 min; consulter les logs locaux.')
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
 deadline=time.monotonic()+25
 while time.monotonic()<deadline:
  d=measure()
  if d['wheel']==1 and abs(d['flow'])>=1 and abs(d['upstream'])>0:
   if want_on and d['clutchoff']==1 and d['downstream']==d['upstream']:
    print('PLAYLAB_TRANSMISSION_ACTIVE_PASS',flush=True);return
   if not want_on and d['clutchon']==1 and d['downstream']==0:
    print('PLAYLAB_TRANSMISSION_STOP_PASS',flush=True);return
  time.sleep(1)
 print('PLAYLAB_WITNESS_REFUSED expected='+('active' if want_on else 'stop'),flush=True)
 raise Refused('Transmission non attestée dans l’état attendu.')
def reset():
 rcon('execute in minecraft:overworld run function tlc_playlab:reset_station')
def smoke():
 zero_players()
 # Restore known baseline before and after the synthetic redstone stimulus.
 reset()
 try:
  witness(True)
  zero_players()
  rcon('execute in minecraft:overworld run setblock 102 73 1 minecraft:lever[face=floor,facing=north,powered=true]')
  witness(False)
  zero_players()
  rcon('execute in minecraft:overworld run setblock 102 73 1 minecraft:lever[face=floor,facing=north,powered=false]')
  witness(True)
 finally:
  zero_players();reset()
 witness(True)
 print('PASS serveur : roue, transmission, arrêt/reprise par signal, puis reset. Aucun joueur testé.')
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
 global MODE
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('action',choices=['start','smoke','reset','stop','status'])
 p.add_argument('--whitelist',help='Premier lancement seulement : 1 à 4 pseudos séparés par des virgules.')
 p.add_argument('--ci',action='store_true',help='Smoke hébergé uniquement, aucune identité joueur ni port publié.')
 args=p.parse_args()
 need(not args.ci or (args.action=='smoke' and args.whitelist is None and os.environ.get('GITHUB_ACTIONS')=='true'
      and os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted'
      and os.environ.get('GITHUB_REPOSITORY')=='Braoux/Minecraft---The-Lost-Civilization'
      and os.environ.get('GITHUB_REF')=='refs/heads/ci/284-playlab-smoke-once'
      and os.environ.get('GITHUB_RUN_ATTEMPT')=='1'),'Mode CI non autorisé.')
 local_docker();data=configure(args.whitelist,args.ci)
 if args.action in ('start','smoke'):
  # Reference-only deterministic archive. Neither alpha nor experimental mods.
  cmd([sys.executable,str(ROOT/'pack/build.py'),'--out',str(ROOT/'dist')],timeout=30)
  MODE='smoke';validate(data)
  if args.action=='start':
   MODE='player';validate(data);MODE='smoke'
  guarded_existing_stop()
  # After this point, any failure must stop the exact project, preserving its volume.
  finished=False
  try:
   print('Qualification du laboratoire sans port ni joueur.',flush=True)
   compose(['up','-d','--force-recreate'],timeout=600)
   wait_ready();runtime_access(data);zero_players();core_runtime_pins();install();print('PLAYLAB_INSTALL_PASS',flush=True);smoke();zero_players();runtime_access(data)
   stop_checked()
   if args.action=='smoke':
    print('PLAYLAB_SMOKE_COMPLETE stopped=1 player_mode=0',flush=True);finished=True;return
   MODE='player'
   # Only reached after a verified success and confirmed stopped smoke instance.
   compose(['up','-d','--force-recreate'],timeout=600)
   wait_ready();need(installed(),'Installation perdue au changement de mode.');runtime_access(data);core_runtime_pins()
   print('Préqualification serveur OK. Client Prism : dist/tlc-lab-core.mrpack, Java 21; serveur 127.0.0.1:25576.')
   finished=True
  finally:
   if not finished:
    stop_checked()
 elif args.action=='reset':
  MODE='player';validate(data);need(installed(),'Laboratoire non installé.');reset();print('Reset station demandé, autres mondes intacts.')
 elif args.action=='stop':
  MODE='smoke';validate(data);stop_checked();print('Laboratoire arrêté, volume conservé.')
 else:
  MODE='smoke';validate(data)
  print('Serveur de laboratoire joignable.' if 'players online' in rcon('list',False) else 'Serveur de laboratoire non prêt.')
if __name__=='__main__':
 try:main()
 except (Refused,subprocess.TimeoutExpired,subprocess.SubprocessError,OSError,ValueError,KeyError):
  print('REFUS / ÉCHEC du contrôle laboratoire. Aucun résultat humain revendiqué. Voir les logs locaux et vérifier l’arrêt.',file=sys.stderr)
  raise SystemExit(2)
