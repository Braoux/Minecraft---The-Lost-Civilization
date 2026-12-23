#!/usr/bin/env python3
"""Dedicated TLC Playlab control; never target another Compose project/world."""
import argparse, ast, gzip, io, json, os, re, secrets, stat, subprocess, sys, time
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
ENVFILE=HERE/'.env'
PROJECT='tlc-playlab-284'
PORT=25576
STAGE='guard'
HUB_LAYOUT_COUNT=9
STATION_LAYOUT_COUNT=27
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
def read_score(key):
 # Only fixed fake-player keys from this synthetic objective.
 need(re.fullmatch(r'[a-z_]{1,24}',key),'Témoin invalide.')
 output=rcon(f'scoreboard players get #{key} tlc_lab')
 m=re.search(r'#'+key+r' has (-?\d+) \[tlc_lab\]',output)
 need(m is not None,'Témoin serveur non lisible.')
 return int(m.group(1))

def decode_spawn(raw):
 # Bounded parser for official level.dat NBT; expose only three spawn integers.
 need(len(raw)<=1<<20,'Taille level.dat inattendue.')
 with gzip.GzipFile(fileobj=io.BytesIO(raw)) as z:data=z.read((8<<20)+1)
 need(len(data)<=8<<20,'NBT trop volumineux.')
 f=io.BytesIO(data);out={};budget=200000
 def take(n):
  need(0<=n<=8<<20,'Longueur NBT invalide.')
  b=f.read(n);need(len(b)==n,'NBT tronqué.');return b
 def integer(n,signed=False):return int.from_bytes(take(n),'big',signed=signed)
 def text():return take(integer(2))
 def skip(t,depth,root=False,capture=False):
  nonlocal budget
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
    else:skip(subtype,depth+1)
  else:raise Refused('Type NBT invalide.')
 need(integer(1)==10,'Racine NBT invalide.');text();skip(10,0,root=True)
 need(f.read(1)==b'' and set(out)=={b'SpawnX',b'SpawnY',b'SpawnZ'},'Spawn non attesté.')
 return tuple(out[k] for k in (b'SpawnX',b'SpawnY',b'SpawnZ'))

def saved_spawn():
 # save-all flush runs only on the dedicated lab during playerless smoke.
 need('Saved the game' in rcon('save-all flush'),'Sauvegarde du spawn non attestée.')
 env={k:v for k,v in os.environ.items() if k not in ('PLAYLAB_WHITELIST','PLAYLAB_RCON_PASSWORD','COMPOSE_PROJECT_NAME','COMPOSE_FILE','COMPOSE_PROFILES','COMPOSE_ENV_FILES')}
 q=subprocess.run(['docker','compose','-p',PROJECT,'--project-directory',str(HERE),
   '-f',str(HERE/('compose.player.yaml' if MODE=='player' else 'compose.yaml')),'--env-file',str(ENVFILE),
   'exec','-T','minecraft','head','-c','1048577','/data/tlc-playlab-284-v1/level.dat'],
   cwd=ROOT,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=30,env=env)
 need(q.returncode==0,'Lecture du spawn non attestée.')
 return decode_spawn(q.stdout)

def sign_lines(pos):
 output=rcon('execute in minecraft:overworld run data get block '+pos+' front_text.messages')
 need(len(output)<=2048 and 'contains the following block data: ' in output,'Panneau non lisible.')
 value=ast.literal_eval(output.split('contains the following block data: ',1)[1])
 need(isinstance(value,list) and len(value)==4 and all(isinstance(s,str) for s in value),'Texte panneau non attesté.')
 lines=[]
 for s in value:
  d=json.loads(s)
  need(isinstance(d,str) or isinstance(d,dict) and set(d)=={'text'} and isinstance(d['text'],str),'Composant panneau inattendu.')
  lines.append(d if isinstance(d,str) else d['text'])
 return lines

def verify_layout():
 global STAGE
 STAGE='hub_layout';zero_players()
 rcon('execute in minecraft:overworld run function tlc_playlab:smoke_layout')
 need(read_score('hub_layout')==HUB_LAYOUT_COUNT,'Géométrie hub non attestée.')
 need(saved_spawn()==(0,71,0),'Spawn réel divergent.')
 need(re.search(r'\bspawnRadius\b.*\b0\b',rcon('gamerule spawnRadius')),'Rayon spawn divergent.')
 signs={
  '5 71 -1':['ATELIER CREATE','Transmission','Marche sur or','pour entrer'],
  '0 71 -3':['TLC LAB v1','Sans campagne','Stations prêtes','selon catalogue'],
  '96 71 5':['TRANSMISSION','Observe la roue','Actionne le','levier deux fois'],
  '104 71 4':['Roue en amont','Toujours active','Sortie stop puis','redémarre'],
  '94 71 7':['HUB','Marche sur or','pour revenir',''],
  '110 71 7':['RESET ATELIER','Marche sur rouge','Remet en état','cette station'],
 }
 need(all(sign_lines(pos)==signs[pos] for pos in ('5 71 -1','0 71 -3')),'Texte panneau hub divergent.')
 print('PLAYLAB_HUB_LAYOUT_PASS spawn=1 hub_pad=1 hub_signs=2',flush=True)
 STAGE='station_layout'
 need(read_score('station_layout')==STATION_LAYOUT_COUNT,'Géométrie station non attestée.')
 need(all(sign_lines(pos)==signs[pos] for pos in ('96 71 5','104 71 4','94 71 7','110 71 7')),'Texte panneau station divergent.')
 print('PLAYLAB_STATION_LAYOUT_PASS layout_checks='+str(STATION_LAYOUT_COUNT)+' return_pad=1 reset_pad=1 signs=4',flush=True)

def assert_block(pos,state):
 rcon('scoreboard players set #block_probe tlc_lab 0')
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
 global STAGE
 STAGE='initial_reset';zero_players()
 # Restore known baseline before and after the synthetic redstone stimulus.
 reset();verify_layout();reset_footprint()
 try:
  STAGE='transmission_active';witness(True)
  zero_players()
  rcon('execute in minecraft:overworld run setblock 102 73 1 minecraft:lever[face=floor,facing=north,powered=true]')
  STAGE='transmission_stop';witness(False)
  zero_players()
  rcon('execute in minecraft:overworld run setblock 102 73 1 minecraft:lever[face=floor,facing=north,powered=false]')
  STAGE='transmission_resume';witness(True)
 finally:
  zero_players();reset()
 STAGE='transmission_reset';witness(True)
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
 global MODE,STAGE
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
 STAGE='local_config';local_docker();data=configure(args.whitelist,args.ci)
 if args.action in ('start','smoke'):
  # Reference-only deterministic archive. Neither alpha nor experimental mods.
  STAGE='pack_build';cmd([sys.executable,str(ROOT/'pack/build.py'),'--out',str(ROOT/'dist')],timeout=30)
  STAGE='compose_config';MODE='smoke';validate(data)
  if args.action=='start':
   MODE='player';validate(data);MODE='smoke'
  print('PLAYLAB_CONFIG_PASS',flush=True)
  STAGE='existing_stop';guarded_existing_stop()
  # After this point, any failure must stop the exact project, preserving its volume.
  finished=False
  try:
   print('Qualification du laboratoire sans port ni joueur.',flush=True)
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
 except Exception:
  print('PLAYLAB_REFUSED stage='+STAGE,file=sys.stderr,flush=True)
  raise SystemExit(2)
