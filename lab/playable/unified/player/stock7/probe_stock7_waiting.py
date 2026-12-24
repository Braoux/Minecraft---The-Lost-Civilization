"""Actual private owner WAITING probe using a disposable mount/user/PID namespace.
Dedicated loopback-only network; if official authentication keys cannot be
validated, refusal is a result, never a bypass. No public listener,
no relay, no whitelist add, no actors, no READY. Never from a live player volume.
Requires genuine native secure-profile effective guard, no fallback.
"""
import argparse,json,os,subprocess,tempfile,uuid
from pathlib import Path
import stock7_local_owner as o
import owner_inputs as i
HERE=Path(__file__).resolve().parent
JAVA=Path('/usr/lib/jvm/java-21-openjdk-amd64')
INNER=HERE/'waiting_probe_inner.py'
INNER_SHA='5cb572a6a4e1496c8d5240354db094653f1ea3832ec63497dd689a9d4f0791bc'
OWNER_SHA='b562197506f01c2891cedcba3b9d9afb2dda58fc17a3f890a68a2aa6eda80a66'
INPUTS_SHA='9dd89bb35d07b732bd35b4485678fee17e81d108d0460f29ce3d0fe117aa92e0'
MARKS=[b'TLC_NATIVE_PLAYER_WAITING',b'TLC_STOCK7_READBACK_WAITING bodies=4 crew_airship_parked=1 players=0 ready=0',
    b'TLC_GROUND_TRAIN_TRIAL_FIXTURES_WAITING stations=2 landings=6 mixins=3 players=0 ready=0',
    b'TLC_STOCK7_SECURE_WAITING_PASS body=4 hooks=3 target_stocks=2 players=0 ready=0 loopback=1 clean_stop=1 release=0']

def command(data,args):
    o.need(data.is_absolute() and data.resolve()==data and data.is_dir() and data.parent==Path('/tmp') and data.name.startswith('tlc-stock7-waiting-') and not data.is_symlink())
    o.need(o.q.sha(INNER)==INNER_SHA and o.q.sha(HERE/'stock7_local_owner.py')==OWNER_SHA and o.q.sha(HERE/'owner_inputs.py')==INPUTS_SHA)
    return ['/usr/bin/bwrap','--unshare-user','--uid','10000','--gid','10000','--unshare-pid','--die-with-parent',
            '--tmpfs','/','--ro-bind','/usr','/usr','--ro-bind','/etc','/etc','--symlink','usr/bin','/bin','--symlink','usr/lib','/lib','--symlink','usr/lib64','/lib64',
            '--proc','/proc','--dev','/dev','--dir','/tmp','--dir','/data','--bind',str(data),'/data','--ro-bind',str(INNER),'/probe.py','--chdir','/data/play','--clearenv','--setenv','PATH','/usr/bin:/bin','--setenv','LANG','C.UTF-8',
            '--','/usr/bin/python3','-B','/probe.py',*args]

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepared',type=Path,required=True);p.add_argument('--release',type=Path,required=True);p.add_argument('--accept-eula',action='store_true',required=True);a=p.parse_args()
    o.need(a.accept_eula and not o.LOCAL_ACTIVE)
    prepared=a.prepared.resolve();release=a.release.resolve()
    data=Path(tempfile.mkdtemp(prefix='tlc-stock7-waiting-',dir='/tmp')).resolve()
    session=str(uuid.uuid4());o.stage.exclusive(data/'.native-owner-session',(session+'\n').encode())
    play,binding,inputs=o.prepare_volume(data,prepared,release,session)
    original=o.q.inventory(play/o.WORLD);o.need(len(original)==173)
    args=o.java_args(JAVA,play,binding,('TLCProbe7',),session)
    common=o.q.module(o.q.ROOT/'tests/crew-checkpoint-native/run_local.py',o.q.COMMON,'owner7_waiting_namespace')
    common.enable_isolated_loopback();ns=common.namespace_id();common.namespace_guard(ns)
    result=subprocess.run(command(data,args),capture_output=True,timeout=330,env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'})
    common.namespace_guard(ns)
    # Output only the fixed proof markers or bounded refusal; no raw JVM output.
    lines=result.stdout.splitlines()
    for line in lines:
        if line in MARKS or line==b'TLC_STOCK7_SECURE_WAITING_REFUSED':print(line.decode('ascii'),flush=True)
    o.need(o.q.sha(release/'seed.tar.gz')==o.l.ARCHIVE and o.q.sha(release/'proof.json')==o.l.PROOF and o.q.sha(release/'provenance.json')==o.l.PROVENANCE)
    i.verify_prepared(prepared,release)
    o.need(json.loads((play/'whitelist.json').read_bytes())==json.loads((play/'ops.json').read_bytes())==[])
    print('TLC_STOCK7_WAITING_PROBE_PRIVATE_RETAINED',flush=True)
    if result.returncode!=0 or lines!=MARKS:
        # Only bounded refusal classification from the private exact probe.
        log=data/'waiting-probe-private.log'
        if log.is_file() and log.stat().st_size<=64<<20:
            raw=log.read_bytes()
            if b'TLC_NATIVE_PLAYER_REFUSED' in raw and b'Failed to request yggdrasil public key' in raw and b'UnknownHostException: api.minecraftservices.com' in raw:
                print('TLC_STOCK7_WAITING_PROBE_REFUSED auth_public_key_fetch=unavailable actors=0 routes=0 release=0',flush=True)
        raise ValueError('secure WAITING not proven')
    print('TLC_STOCK7_WAITING_PROBE_COMPLETE exact_owner_jar=1 archive_unchanged=1 public_listener=0 release=0',flush=True)
if __name__=='__main__':main()
