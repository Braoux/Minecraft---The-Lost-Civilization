"""Actual kernel/UID/PID relay-authority fixture, not a game or fake player.
Starts only a synthetic loopback TCP listener under private PID1 and uid10000.
No auth, Minecraft, public socket, file distribution or player data.
"""
import json,os,subprocess,tempfile,uuid
from pathlib import Path
import owner_inputs as i
import transport_authority as t
HERE=Path(__file__).resolve().parent
INNER=r'''
import hashlib,json,os,subprocess,sys,uuid
from pathlib import Path
sys.path.insert(0,'/probe')
import transport_authority as t
assert os.getpid()==1 and os.getuid()==10000
data=Path('/data')
session=str(uuid.uuid4());world=str(uuid.uuid4())
raw=b'closed synthetic roster, no Minecraft entity'
binding={'schema':2,'profile_sha256':t.PROFILE,'host_sha256':t.HOST,'export_schema':7,'export_commit':t.SOURCE,
    'export_archive_sha256':t.ARCHIVE,'export_proof_sha256':t.PROOF,'export_provenance_sha256':t.PROVENANCE,
    'world':world,'stock_roster_sha256':hashlib.sha256(raw).hexdigest()}
def put(path,raw):
    with os.fdopen(os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'wb') as f:f.write(raw)
(data/'play').mkdir(mode=0o700);put(data/'play'/'.tlc-stock-access-roster',raw)
put(data/'.native-owner-session',(session+'\n').encode());put(data/'native-owner.json',t.canonical(binding))
child=subprocess.Popen([sys.executable,'-c','import socket,sys;s=socket.socket();s.bind(("127.0.0.1",25565));s.listen(1);print("SYNTHETIC_LISTENER_READY",flush=True);sys.stdin.buffer.readline();s.close()'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
try:
    assert child.stdout.readline()==b'SYNTHETIC_LISTENER_READY\n'
    try:t.authorized(session.replace('-',''));raise AssertionError('pre-ready allowed')
    except (ValueError,FileNotFoundError):pass
    marker=t.record(binding,session,child.pid,2)
    put(data/t.AUTHORITY,t.canonical(marker))
    assert t.authorized(session.replace('-',''))
    child.stdin.write(b'close\n');child.stdin.flush();assert child.wait(timeout=5)==0
    try:t.authorized(session.replace('-',''));raise AssertionError('stale process allowed')
    except (ValueError,FileNotFoundError,ProcessLookupError):pass
    (data/t.AUTHORITY).unlink()
    print('TLC_STOCK7_AUTHORITY_KERNEL_PASS pre_ready_refused=1 owned_listener=1 stale_process_refused=1 revoked=1 game=0')
finally:
    if child.poll() is None:child.kill();child.wait(timeout=5)
'''
def main():
    q=i.q;c=q.module(q.ROOT/'tests/crew-checkpoint-native/run_local.py',q.COMMON,'owner7_authority_namespace')
    with tempfile.TemporaryDirectory(prefix='tlc-stock7-authority-') as name:
        d=Path(name);c.enable_isolated_loopback();ns=c.namespace_id()
        r=subprocess.run(['/usr/bin/bwrap','--unshare-user','--uid','10000','--gid','10000','--unshare-pid','--as-pid-1','--die-with-parent',
            '--tmpfs','/','--ro-bind','/usr','/usr','--ro-bind','/etc','/etc','--symlink','usr/bin','/bin','--symlink','usr/lib','/lib','--symlink','usr/lib64','/lib64',
            '--proc','/proc','--dev','/dev','--dir','/tmp','--dir','/data','--bind',str(d),'/data','--dir','/probe','--ro-bind',str(HERE/'transport_authority.py'),'/probe/transport_authority.py',
            '--clearenv','--setenv','PATH','/usr/bin:/bin','--setenv','LANG','C.UTF-8','--','/usr/bin/python3','-B','-c',INNER],
            capture_output=True,timeout=15,env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'})
        c.namespace_guard(ns)
        if r.returncode:print(r.stderr.decode('utf-8','replace')[:2000]);raise ValueError('authority fixture refused')
        expected=b'TLC_STOCK7_AUTHORITY_KERNEL_PASS pre_ready_refused=1 owned_listener=1 stale_process_refused=1 revoked=1 game=0'
        i.need(r.stdout.strip()==expected);print(expected.decode(),flush=True)
if __name__=='__main__':main()
