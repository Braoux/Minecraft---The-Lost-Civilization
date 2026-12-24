"""Read-only-in-authority schema7 roster. Strict importer verifies a disposable
private clone; no live owner/world mutation, route, actor or release authority.
"""
import base64, re, sys, tempfile, uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'crew_airship'))
import import_seed7 as i
import sable_roster4
NAMES=tuple(sorted(i.MARKERS))
UUID=rb'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}'
SLOT=rb'(?:0|[1-9][0-9]{0,4})'
POSE=rb'(?:-?0x[0-9a-f]+\.[0-9a-f]+p-?\d+\n){3}'
PATTERNS={'.attempt':rb'ONE CLOSED INSTALL\n','.cart':UUID+rb'\n','.stocks':rb'(?:'+UUID+rb'\n){3}',
 '.camp-stock':rb'(?:'+UUID+rb'\n){2}','.train-stock':UUID+rb'\n'+POSE,'.crew-train-stock':UUID+rb'\n'+POSE,
 '.ground-stock':UUID+rb'\n'+SLOT+rb'\n','.naval-stock':UUID+rb'\n'+SLOT+rb'\n'+POSE,
 '.sub415-stock':UUID+rb'\n'+SLOT+rb'\n','.crew-airship-stock':UUID+rb' '+SLOT+rb' 91\n'}
def need(ok):
    if not ok:raise ValueError('schema7 roster binding')
def make(marker_data,world,archive_sha,proof_sha,provenance_sha,source_commit):
    """Serialization only, not an archive verifier. Use from_approved_archive."""
    need(type(world) is str and str(uuid.UUID(world))==world and uuid.UUID(world).version==4)
    need((archive_sha,proof_sha,provenance_sha,source_commit)==(i.ARCHIVE_SHA,i.PROOF_SHA,i.PROVENANCE_SHA,i.SOURCE_COMMIT))
    need(type(marker_data) is dict and tuple(sorted(marker_data))==NAMES)
    ids=[]
    for n in NAMES:
        value=marker_data[n];need(type(value) is bytes and 0<len(value)<=128 and re.fullmatch(PATTERNS[n],value) is not None)
        ids.extend(re.findall(UUID,value))
        if n in ('.train-stock','.crew-train-stock','.naval-stock'):
            import math
            start=2 if n=='.naval-stock' else 1
            need(all(math.isfinite(float.fromhex(x.decode('ascii'))) for x in value.splitlines()[start:]))
    need(len(ids)==12 and len(set(ids))==12 and all(uuid.UUID(x.decode()).int!=0 for x in ids))
    need(len(sable_roster4.marker_roster(marker_data))==4)
    header=f'TLC_STOCK_ACCESS_7 {world} {archive_sha} {proof_sha} {provenance_sha} {source_commit}\n'.encode('ascii')
    raw=header+b''.join(n.encode('ascii')+b' '+base64.b64encode(marker_data[n])+b'\n' for n in NAMES)
    need(0<len(raw)<=2048);return raw
def from_approved_archive(archive,proof_path,provenance_path,world):
    """Strictly re-import in a private temporary directory and read only its
    synthetic verified marker bytes. No live owner path is accepted or changed.
    """
    with tempfile.TemporaryDirectory(prefix='tlc-roster7-') as tmp:
        dest=Path(tmp).resolve()/'verified'
        receipt=i.extract_seed(archive,proof_path,provenance_path,dest)
        need(receipt=={'schema':7,'fixture':'joint_crew_airship_ground64_v1','ground_target_rpm':64,'world_files':173,
            'receipts':10,'sable_bodies':4,'stock_fixtures':12,'archive_sha256':i.ARCHIVE_SHA,'player_release':False})
        data=i.q.receipts(dest)
        return make(data,world,i.ARCHIVE_SHA,i.PROOF_SHA,i.PROVENANCE_SHA,i.SOURCE_COMMIT)
