#!/usr/bin/env python3
"""Dedicated TLC Playlab control; never target another Compose project/world."""
import argparse, ast, gzip, hashlib, io, json, os, re, secrets, shlex, stat, subprocess, sys, threading, time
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
def readonly_public_input(path,expected,grant=False):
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
   labels=re.findall(r'^PLAYLAB_PRESEED_REFUSED stage=(inputs|volume_guard|existing_fixture|fresh_fixture|fixture_verify|empty_whitelist)
