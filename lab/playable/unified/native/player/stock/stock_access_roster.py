"""Pure serialization of the strict schema-2 import's already verified markers.
No extraction, activation, filesystem write, authority upgrade, or secrets."""
import base64
import re
import uuid
from pathlib import Path
import sys
sys.path[:0]=[str(Path(__file__).resolve().parents[1]),str(Path(__file__).resolve().parents[2])]
import seed_export
NAMES=('.attempt','.camp-stock','.cart','.crew-train-stock','.ground-stock','.naval-stock','.stocks','.sub415-stock','.train-stock')
def make(marker_data,world,proof_sha256,*,schema=2):
    """Only call after extract_seed has proved archive/receipt/marker bytes.
    Caller binds resulting digest to exact world and proof; never accept
    arbitrary user-supplied marker_data or rederive stock identities in game."""
    if type(world) is not str or str(uuid.UUID(world))!=world or uuid.UUID(world).version!=4 or type(proof_sha256) is not str or not re.fullmatch(r'[a-f0-9]{64}',proof_sha256):raise ValueError('roster binding')
    seed_export.validate_markers(marker_data,schema=schema)
    if tuple(sorted(marker_data))!=NAMES:raise ValueError('roster set')
    body=(f'TLC_STOCK_ACCESS_1 {world} {proof_sha256}\n').encode('ascii')
    body+=b''.join(n.encode('ascii')+b' '+base64.b64encode(marker_data[n])+b'\n' for n in NAMES)
    if not 0<len(body)<=2048:raise ValueError('roster bound')
    return body

def from_approved_archive(archive,proof,expected,world):
    """Re-read only the synthetic marker bytes from the exact already imported
    archive. Caller requires a successful strict seed import (fresh) or exact
    preserved owner binding (resume); this is not a replacement importer."""
    import tarfile
    import seed_import11 as importer
    schema=expected.get('schema',2)
    if schema==4:
        import joint_stock_lineage as joint
        p=joint.proof_receipt(proof,expected)
    else:p=importer.proof_receipt(proof,expected)
    if archive.stat().st_size!=p['archive_bytes'] or importer.digest(archive)!=p['archive_sha256']:raise ValueError('roster archive pin')
    marker_data={};seen=set()
    with tarfile.open(archive,'r:gz') as t:
        first=t.next()
        if first is None or not importer.uint(first.size,1,1<<20) or not importer.member(first,'manifest.json',first.size):raise ValueError('roster manifest')
        data=t.extractfile(first).read(first.size+1)
        if len(data)!=first.size or importer.sha(data)!=p['manifest_sha256']:raise ValueError('roster manifest pin')
        _,entries=importer.manifest(data,p,schema=schema)
        while (item:=t.next()) is not None:
            n=item.name
            if n not in entries or n in seen or not importer.member(item,n,entries[n]['bytes']):raise ValueError('roster member')
            if n.startswith('markers/'):
                raw=t.extractfile(item).read(item.size+1)
                if len(raw)!=item.size or importer.sha(raw)!=entries[n]['sha256']:raise ValueError('roster marker pin')
                marker_data[n[8:]]=raw
            seen.add(n)
    if seen!=set(entries) or importer.digest(archive)!=p['archive_sha256']:raise ValueError('roster archive inventory')
    return make(marker_data,world,expected['proof_sha256'],schema=schema)
