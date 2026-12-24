#!/usr/bin/env python3
"""Local prequalification only: initialize a fresh isolated synthetic world, then serve a copy."""
import datetime as dt
import gzip
import io
import json
import os
import re
import secrets
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'native'))
import run_closed as q

PREP=Path('/opt/tlc/prepared')
DATA=Path('/data')
WORLD=q.WORLD
JAVA=Path(os.environ.get('JAVA_HOME','/opt/java/openjdk')).resolve()
PLAN=json.loads((HERE.parent/'plan.json').read_text())
# Stable menu number = position in original 19-station plan. Coordinates are
# derived from the native fixture geometry, not from placeholder hub cells.
LANDINGS={
 'create':(96.5,71,8.5), 'rail':(204.5,71,2.5), 'ground':(788.5,-58,40.5),
 'train':(773.5,-59,1029.5), 'crew120':(1797.5,-59,1029.5),
 'naval':(755.5,-51,-1023.5), 'civilair':(4096.5,71,-15.5),
 'space':(-773.5,65,0.5), 'discovery':(-1792.5,-60,1028.5),
 'camp':(-763.5,-60,-1015.5)}
STATIONS={i:s for i,s in enumerate(PLAN['stations'],1)}
OBJECTIVES={'visits':'tlc_visits','pass':'tlc_pass','fail':'tlc_fail','blocked':'tlc_block'}

def need(test,msg):
    if not test:raise RuntimeError(msg)

def write_json(path,value):
    temp=path.with_name(path.name+'.tmp')
    temp.write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    temp.replace(path)

def stamp():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')

def datapack(path):
    def put(name,value):
        f=path/name;f.parent.mkdir(parents=True,exist_ok=True)
        f.write_text(value,encoding='utf-8')
    def fn(name,lines):put('data/tlc_lab/function/'+name+'.mcfunction','\n'.join(lines)+'\n')
    def message(obj):return 'tellraw @s '+json.dumps(obj,ensure_ascii=False,separators=(',',':'))
    put('pack.mcmeta',json.dumps({'pack':{'pack_format':48,'description':'TLC Lab local - navigation et observations'}}))
    for tag in ('load','tick'):
        put('data/minecraft/tags/function/'+tag+'.json',json.dumps({'values':['tlc_lab:'+tag]}))
    fn('load',['scoreboard objectives add '+x+' trigger' for x in ('tlc_station','tlc_menu','tlc_result')]+
       ['scoreboard objectives add '+x+' dummy' for x in ('tlc_here','tlc_seen',*OBJECTIVES.values())]+
       ['execute in minecraft:overworld run setworldspawn 0 71 5','gamerule spawnRadius 0','gamerule keepInventory true','say TLC_ROUTES_LOADED'])
    menu=[message({'text':'TLC — laboratoire commun | cliquez sur une station','color':'gold','bold':True}),
          message({'text':'[0] Retour au hub','color':'aqua','clickEvent':{'action':'run_command','value':'/trigger tlc_station set 100'}})]
    for i,s in STATIONS.items():
        ready=s['id'] in LANDINGS
        item={'text':f"[{i}] {s['label']}"+('' if ready else ' — non installée'),'color':'green' if ready else 'gray'}
        if ready:item['clickEvent']={'action':'run_command','value':f'/trigger tlc_station set {i}'}
        menu.append(message(item))
    menu.append(message({'text':'Descendez du véhicule avant de voyager. /trigger tlc_menu réaffiche cette liste.','color':'yellow'}))
    fn('menu',menu)
    fn('welcome',['scoreboard players set @s tlc_seen 1','function tlc_lab:menu'])
    tick=['scoreboard players enable @a '+o for o in ('tlc_menu','tlc_station','tlc_result')]
    # Use add 0 for creation of absent scores; seat guard applies to vanilla
    # vehicles, the player remains responsible for leaving modded vehicles.
    tick+=['scoreboard players add @a tlc_seen 0','execute as @a[scores={tlc_seen=0}] run function tlc_lab:welcome',
           'execute as @a[scores={tlc_menu=1..}] run function tlc_lab:menu','scoreboard players reset @a[scores={tlc_menu=1..}] tlc_menu']
    tick+=['execute as @a[scores={tlc_station=1..}] if entity @s[nbt={RootVehicle:{}}] run function tlc_lab:mounted']
    fn('mounted',[message({'text':'Quittez votre véhicule avant de vous déplacer.','color':'red'}),'scoreboard players reset @s tlc_station'])
    # Default trigger scores are zero; hub uses explicit positive id 100.
    for i in [*STATIONS,100]:
        if i!=100 and STATIONS[i]['id'] not in LANDINGS:continue
        point=(0.5,71,5.5) if i==100 else LANDINGS[STATIONS[i]['id']]
        lines=[f'execute in minecraft:overworld run tp @s {point[0]} {point[1]} {point[2]}',
               f'scoreboard players set @s tlc_here {0 if i==100 else i}',
               'scoreboard players reset @s tlc_station']
        if i!=100:
            sid=STATIONS[i]['id']
            lines += [f'scoreboard players add #{sid} tlc_visits 1',
                      message({'text':STATIONS[i]['label']+' — résultat de votre essai : ','color':'gold'}),
                      message([{'text':'[Réussi] ','color':'green','clickEvent':{'action':'run_command','value':'/trigger tlc_result set 1'}},
                               {'text':'[Échec] ','color':'red','clickEvent':{'action':'run_command','value':'/trigger tlc_result set 2'}},
                               {'text':'[Bloqué]','color':'yellow','clickEvent':{'action':'run_command','value':'/trigger tlc_result set 3'}}])]
        else:lines+=['function tlc_lab:menu']
        fn('go/'+str(i),lines)
        tick.append(f'execute as @a[scores={{tlc_station={i}}}] run function tlc_lab:go/{i}')
    fn('unavailable',[message({'text':'Cette destination n’est pas disponible. /trigger tlc_menu','color':'gray'}),'scoreboard players reset @s tlc_station'])
    tick += ['execute as @a[scores={tlc_station=1..}] run function tlc_lab:unavailable',
             'execute as @a[scores={tlc_station=..-1}] run function tlc_lab:unavailable']
    for i,s in STATIONS.items():
        if s['id'] not in LANDINGS:continue
        for code,outcome in ((1,'pass'),(2,'fail'),(3,'blocked')):
            fn(f'result/{i}_{code}',[f'scoreboard players add #{s["id"]} {OBJECTIVES[outcome]} 1',
                message({'text':'Observation enregistrée.','color':'green'}),'scoreboard players reset @s tlc_result'])
            tick.append(f'execute as @a[scores={{tlc_here={i},tlc_result={code}}}] run function tlc_lab:result/{i}_{code}')
    tick+=['execute as @a[scores={tlc_result=1..}] run tellraw @s {"text":"Choisissez d’abord une station.","color":"gray"}',
           'scoreboard players reset @a[scores={tlc_result=1..}] tlc_result']
    fn('tick',tick)

def prepare():
    PREP.mkdir();(PREP/'home').mkdir()
    d,mods=q.c.prefetch(PREP,JAVA)
    entries,_=q.union_profile.prefetch(PREP/'hold',q.r,mods)
    host=q.compile_host(PREP,JAVA,d,mods,entries)
    need(host.is_file(),'compilation du générateur')
    print('TLC_PREPARED',flush=True)

def java_cmd():
    return [str(JAVA/'bin/java'),'-Xms1G','-Xmx4G']

def eula():
    need(os.environ.get('TLC_EULA')=='accepted','EULA Minecraft non acceptée')
    need(os.getuid()!=0,'ne pas exécuter en root')

def initialize():
    eula()
    need({p.name for p in Path('/sys/class/net').iterdir()}=={'lo'},'seed: réseau non isolé')
    play=DATA/'play'
    if play.exists():
        need((play/'.tlc-player-seal').read_text()=='TLC_UNIFIED_PLAYER_010\n','volume non reconnu')
        print('TLC_WORLD_REUSED',flush=True);return
    pending=DATA/'.play-pending'
    need(not pending.exists(),'initialisation précédente interrompue : conserver le volume pour diagnostic')
    d,mods=PREP/'installed',PREP/'core'
    entries,_=q.union_profile.profile()
    host=PREP/'tlc-unified-core-proof.jar'
    with tempfile.TemporaryDirectory(prefix='tlc-seed-') as temp:
        nonce=secrets.token_hex(16)
        root=q.mk(Path(temp),nonce,d,mods,host,'seed','union',entries)
        lib=q.r.index(d/'libraries',900<<20)
        q.check_runtime(root,host,lib,entries,'union')
        log=Path(temp)/'seed.log'
        cmd=java_cmd()+['-Dtlc.unified.qa.armed=true','-Dtlc.unified.qa.mode=seed',f'-Dtlc.unified.qa.nonce={nonce}',
             f'-Dtlc.unified.qa.root={root}','-Dtlc.unified.qa.profile=union','@'+str(q.r.ARGS),'nogui']
        print('Génération native des dix stations (sans joueur, sans réseau)...',flush=True)
        with log.open('wb') as f:
            f.write(b'TLC_UNIFIED_CORE_NAMESPACE_LOOPBACK_ONLY\n');f.flush()
            p=subprocess.Popen(cmd,cwd=root,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,start_new_session=True,
                env={'HOME':str(root/'home'),'JAVA_HOME':str(JAVA),'PATH':f'{JAVA}/bin:/usr/bin:/bin','LANG':'C.UTF-8'})
            began=time.monotonic()
            try:
                while p.poll() is None:
                    need(time.monotonic()-began<260,'seed: délai dépassé')
                    need(log.stat().st_size<=q.MAX_LOG,'seed: journal trop volumineux')
                    if (root/WORLD).exists():q.c.live_world_budget(root/WORLD)
                    time.sleep(.5)
            finally:
                if p.poll() is None:q.c.stop_group(p)
        with log.open('rb') as f:raw=f.read(q.MAX_LOG+1)
        marks=q.parse(raw,p.returncode,'seed','union')
        if not marks:
            shutil.copyfile(log,DATA/'seed-diagnostic.log')
            for marker in q.diagnostics(raw):print('TLC_SEED_DIAGNOSTIC '+marker,flush=True)
            raise RuntimeError('Seed non validé; voir seed-diagnostic.log dans le volume.')
        for m in marks:print(m,flush=True)
        q.check_runtime(root,host,lib,entries,'union');q.inventory(root)
        pending.mkdir()
        shutil.copytree(root/WORLD,pending/WORLD)
        shutil.copytree(d/'libraries',pending/'libraries')
        shutil.copytree(mods,pending/'mods')
        (pending/'home').mkdir()
        # The closed proof mod is never installed in the player server.
        datapack(pending/WORLD/'datapacks'/'tlc_player_routes')
        props=q.properties()
        props.update({'server-ip':'0.0.0.0','server-port':'25565','gamemode':'creative','force-gamemode':'true','max-players':'4',
                      'allow-flight':'true','enable-status':'true','initial-enabled-packs':'vanilla,file/tlc_unified_closed,file/tlc_player_routes'})
        (pending/'server.properties').write_text(''.join(f'{k}={v}\n' for k,v in props.items()),encoding='ascii')
        for n in ('ops.json','whitelist.json'):(pending/n).write_text('[]\n',encoding='ascii')
        (pending/'eula.txt').write_text('eula=true\n',encoding='ascii')
        (pending/'.tlc-player-seal').write_text('TLC_UNIFIED_PLAYER_010\n')
        pending.rename(play)
    print('TLC_WORLD_READY stations=10',flush=True)

# Minimal bounded reader for the vanilla compressed scoreboard.dat. No third-party
# dependency and no data from the campaign world is accessed.
def scoreboard(path):
    if not path.exists():return {}
    with gzip.open(path,'rb') as f:raw=f.read((8<<20)+1)
    need(len(raw)<=8<<20,'scoreboard trop volumineux')
    b=io.BytesIO(raw)
    def read(n):
        need(0<=n<=8<<20,'longueur NBT')
        v=b.read(n);need(len(v)==n,'NBT tronqué');return v
    def number(fmt):return struct.unpack('>'+fmt,read(struct.calcsize('>'+fmt)))[0]
    def string():return read(number('H')).decode('utf-8','replace')
    def value(t,depth=0):
        need(depth<32,'profondeur NBT')
        if t in (1,2,3,4,5,6):return number({1:'b',2:'h',3:'i',4:'q',5:'f',6:'d'}[t])
        if t==8:return string()
        if t==7:return read(number('i'))
        if t==9:
            child=number('B');n=number('i');need(0<=n<=100000,'longueur liste NBT')
            return [value(child,depth+1) for _ in range(n)]
        if t==10:
            out={}
            while True:
                k=number('B')
                if not k:return out
                name=string();out[name]=value(k,depth+1)
        if t in (11,12):return read(number('i')*(4 if t==11 else 8))
        raise RuntimeError('type NBT inattendu')
    need(number('B')==10,'racine scoreboard');string()
    data=value(10).get('data',{})
    scores=data.get('PlayerScores',[])
    return {(r['Name'],r['Objective']):r['Score'] for r in scores if {'Name','Objective','Score'}<=r.keys()}

def report(root,started,code,ready,report_path):
    error=None;scores={}
    if code==0 and ready:
        try:scores=scoreboard(root/WORLD/'data'/'scoreboard.dat')
        except Exception as exc:error=str(exc)
    rows=[]
    for i,s in STATIONS.items():
        available=s['id'] in LANDINGS
        counts={k:scores.get(('#'+s['id'],v),0) for k,v in OBJECTIVES.items()} if ready and code==0 and not error and available else None
        rows.append({'number':i,'station':s['id'],'label':s['label'],'installed':available,'observations':counts})
    write_json(report_path,{'schema':1,'scope':'préqualification; observations manuelles, pas une certification','started_utc':started,
        'ended_utc':stamp(),'clean_shutdown':code==0 and ready,'exit_code':code,'scoreboard_error':error,'stations':rows})
    print('TLC_SESSION_REPORT '+str(report_path),flush=True)

def play(smoke=False):
    eula();root=DATA/'play'
    need((root/'.tlc-player-seal').read_text()=='TLC_UNIFIED_PLAYER_010\n','carte non initialisée')
    names=[] if smoke else os.environ.get('TLC_PLAYERS','').split(',')
    need(smoke or (1<=len(names)<=4 and len(set(n.lower() for n in names))==len(names) and all(re.fullmatch(r'[A-Za-z0-9_]{3,16}',n) for n in names)),'pseudos Minecraft invalides')
    (root/'whitelist.json').write_text('[]\n')
    report_path=DATA/'session-report.json'
    report_path.unlink(missing_ok=True)
    started=stamp();ready=False;done=False;loaded=False;announced=False
    cmd=java_cmd()+['@'+str(q.r.ARGS),'nogui']
    env={**os.environ,'HOME':str(root/'home')}
    with subprocess.Popen(cmd,cwd=root,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors='replace',bufsize=1,env=env) as p:
        lock=threading.Lock()
        def send(s):
            with lock:
                try:p.stdin.write(s+'\n');p.stdin.flush()
                except (BrokenPipeError,ValueError):pass
        def stop(*_):send('stop')
        signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
        def console():
            for line in sys.stdin:
                send(line.rstrip('\r\n'))
        if not smoke:threading.Thread(target=console,daemon=True).start()
        smoke_ok=False
        for line in p.stdout:
            print(line,end='',flush=True)
            if not done and 'Done (' in line and 'For help' in line:
                done=True
                # A new pack is normally auto-enabled; explicit enable handles
                # a saved Disabled list. Its load function emits the marker.
                send('datapack enable "file/tlc_player_routes"')
                send('function tlc_lab:load')
            if 'TLC_ROUTES_LOADED' in line:loaded=True
            if done and loaded and not announced:
                announced=True
                for o in (*OBJECTIVES.values(),'tlc_here','tlc_seen'):send('scoreboard players reset * '+o)
                send('say TLC_LOCAL_LAB_READY')
            if announced and not ready and 'TLC_LOCAL_LAB_READY' in line:
                ready=True
                if smoke:
                    send('datapack list enabled')
                    send('scoreboard objectives list')
                    send('stop')
                    smoke_ok=True
                else:
                    for n in names:send('whitelist add '+n)
                    print('>>> Connectez-vous quand votre pseudo est ajouté : localhost:25565',flush=True)
        code=p.wait()
    report(root,started,code,ready,report_path)
    return 0 if code==0 and ready and (not smoke or smoke_ok) else 1

if __name__=='__main__':
    action=sys.argv[1]
    if action=='prepare':prepare()
    elif action=='seed':initialize()
    elif action in ('play','smoke'):sys.exit(play(action=='smoke'))
    else:raise SystemExit('action inconnue')
