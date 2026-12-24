"""Read-only local relay gate. No listener, process launch, or player authority.
The owning process writes a fresh private READY receipt after real native gates
and verified whitelist. A standalone watchdog must verify it every renewal.
"""
import argparse,hashlib,json,os,re,stat,sys,uuid
from pathlib import Path
DATA=Path('/data')
AUTHORITY='.native-transport-authority'
PROFILE='f8f32961ace5525997aa931095831e7581b008888a5b0506b0ebd58de51df7cd'
HOST='5328abddbd38714f805220d930e32ac281a7aed8b1ef8a5ed6c87121d23920d6'
ARCHIVE='1a4441b829f01c83ad462e28cee79f9c6c099c469135987da11a692d2f33fadc'
PROOF='225ed7643c817be477456ef92ea7fa57cd4988db61ddccccf6f852789b9f59d7'
PROVENANCE='bcebb34536b87d88159e11a99dd051baf35d4f32086453711a2cfae7a3317790'
SOURCE='334fc3523895b5a06ed5251ef7981da45bcd74f9'

def need(ok):
    if not ok:raise ValueError('stock7 transport authority refused')
def canonical(value):return (json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode('ascii')
def v4(value):
    need(type(value) is str and str(uuid.UUID(value))==value and uuid.UUID(value).version==4)
    return value
def private_read(path,limit):
    need(path.is_absolute() and path.resolve()==path and not path.is_symlink())
    def sig(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_size,s.st_ctime_ns,s.st_mtime_ns)
    before=path.lstat();need(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_uid==os.getuid() and stat.S_IMODE(before.st_mode)==0o600 and 0<before.st_size<=limit)
    fd=os.open(path,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0))
    try:
        need(sig(os.fstat(fd))==sig(before))
        with os.fdopen(fd,'rb',closefd=False) as f:raw=f.read(limit+1)
        need(len(raw)==before.st_size and sig(os.fstat(fd))==sig(before) and sig(path.lstat())==sig(before))
    finally:os.close(fd)
    return raw
def process_start(pid,ppid):
    need(type(pid) is int and pid>1 and type(ppid) is int and ppid==1)
    proc=Path('/proc')/str(pid)
    raw=(proc/'stat').read_text();need(len(raw)<=8192 and raw.startswith(str(pid)+' ('))
    fields=raw.rsplit(')',1)[1].split()
    need(len(fields)>19 and fields[0] not in ('Z','X') and int(fields[1])==ppid)
    status=(proc/'status').read_text();need(len(status)<=16384)
    rows=[line.split()[1:] for line in status.splitlines() if line.startswith('Uid:')]
    need(rows==[[str(os.getuid())]*4])
    start=fields[19];need(re.fullmatch('[1-9][0-9]{0,20}',start) is not None)
    return start
def java_listener(pid):
    owned=set()
    for fd in (Path('/proc')/str(pid)/'fd').iterdir():
        try:link=os.readlink(fd)
        except FileNotFoundError:continue
        m=re.fullmatch(r'socket:\[([0-9]+)\]',link)
        if m:owned.add(m[1])
    target=[];ours=[]
    for family,name in ((4,'/proc/net/tcp'),(6,'/proc/net/tcp6')):
        with open(name,'rb') as f:raw=f.read((1<<20)+1)
        need(len(raw)<=1<<20)
        for line in raw.decode('ascii').splitlines()[1:]:
            p=line.split();need(len(p)>=10)
            if p[3]!='0A':continue
            local=p[1].split(':');need(len(local)==2)
            v=(family,local[0],int(local[1],16))
            if v[2]==25565:target.append((*v,p[9]))
            if p[9] in owned:ours.append(v)
    need(ours==[(4,'0100007F',25565)] and len(target)==1 and target[0][3] in owned)
    return True

def record(binding,session,pid,stations):
    need(os.getpid()==1 and os.getuid()==10000 and type(stations) is int and stations in (1,2))
    v4(session);world=v4(binding['world']);need(session!=world and binding['host_sha256']==HOST and binding['profile_sha256']==PROFILE)
    need(java_listener(pid))
    return {'schema':1,'session':session,'world':world,'profile_sha256':PROFILE,'host_sha256':HOST,
            'owner_pid':1,'java_pid':pid,'java_start':process_start(pid,1),'available_stations':stations,
            'ready':True,'release_ready':False}

def authorized(session):
    need(os.getuid()==10000 and type(session) is str and re.fullmatch('[0-9a-f]{32}',session) is not None)
    sid=v4(str(uuid.UUID(hex=session)))
    need(private_read(DATA/'.native-owner-session',128)==(sid+'\n').encode('ascii'))
    raw=private_read(DATA/'native-owner.json',4096);binding=json.loads(raw);need(canonical(binding)==raw)
    need(binding['schema']==2 and binding['profile_sha256']==PROFILE and binding['host_sha256']==HOST
         and binding['export_schema']==7 and binding['export_commit']==SOURCE and binding['export_archive_sha256']==ARCHIVE
         and binding['export_proof_sha256']==PROOF and binding['export_provenance_sha256']==PROVENANCE)
    world=v4(binding['world']);need(world!=sid)
    roster=binding['stock_roster_sha256'];need(type(roster) is str and re.fullmatch('[a-f0-9]{64}',roster) is not None)
    need(hashlib.sha256(private_read(DATA/'play'/'.tlc-stock-access-roster',2048)).hexdigest()==roster)
    raw=private_read(DATA/AUTHORITY,2048);value=json.loads(raw);need(canonical(value)==raw)
    pid=value['java_pid'];need(type(pid) is int and pid>1 and type(value['available_stations']) is int and value['available_stations'] in (1,2))
    expected={'schema':1,'session':sid,'world':world,'profile_sha256':PROFILE,'host_sha256':HOST,
              'owner_pid':1,'java_pid':pid,'java_start':process_start(pid,1),'available_stations':value['available_stations'],
              'ready':True,'release_ready':False}
    need(value==expected and java_listener(pid))
    need(private_read(DATA/AUTHORITY,2048)==raw and private_read(DATA/'.native-owner-session',128)==(sid+'\n').encode('ascii'))
    return True

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--session',required=True);a=p.parse_args()
    try:
        need(authorized(a.session));print('TLC_STOCK7_TRANSPORT_AUTHORIZED',flush=True)
    except Exception:print('TLC_STOCK7_TRANSPORT_REFUSED',flush=True);raise SystemExit(2)
