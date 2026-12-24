"""Exact schema7 candidate identity and owner seal. No authority to launch.
Local provenance is a SHA-256, never disguised as a hosted Actions run ID.
No player data, copy, network, or activation in this module.
"""
import re
import uuid

SCHEMA=7
SOURCE='334fc3523895b5a06ed5251ef7981da45bcd74f9'
ARCHIVE='1a4441b829f01c83ad462e28cee79f9c6c099c469135987da11a692d2f33fadc'
PROOF='225ed7643c817be477456ef92ea7fa57cd4988db61ddccccf6f852789b9f59d7'
PROVENANCE='bcebb34536b87d88159e11a99dd051baf35d4f32086453711a2cfae7a3317790'
PROFILE='f8f32961ace5525997aa931095831e7581b008888a5b0506b0ebd58de51df7cd'
GROUND_PLAN='141aa5285c42e5ef26e13f11c71517a05bf14ea2e9a82b112d1733e720dc5b55'
STOCKS=12
SABLE=4
RECEIPTS=10
READY=False

def need(ok):
    if not ok: raise ValueError('stock7 exact lineage refused')

def v4(value):
    need(type(value) is str)
    parsed=uuid.UUID(value)
    need(str(parsed)==value and parsed.version==4)
    return value

def hex64(value):
    return type(value) is str and re.fullmatch('[a-f0-9]{64}',value) is not None

def candidate():
    return {'export_schema':SCHEMA,'export_commit':SOURCE,'export_archive_sha256':ARCHIVE,'export_proof_sha256':PROOF,'export_provenance_sha256':PROVENANCE}

def exact(info):
    return type(info) is dict and type(info.get('export_schema')) is int and all(info.get(k)==v for k,v in candidate().items()) and 'export_run' not in info

def make_binding(world,host,roster):
    need(hex64(host) and hex64(roster))
    return {'schema':2,'world':v4(world),'profile_sha256':PROFILE,'host_sha256':host,'stock_roster_sha256':roster,**candidate()}

def validate_binding(info):
    need(exact(info) and set(info)==set(candidate())|{'schema','world','profile_sha256','host_sha256','stock_roster_sha256'}
         and type(info['schema']) is int and info['schema']==2 and info['profile_sha256']==PROFILE)
    need(v4(info['world'])==info['world'] and hex64(info['host_sha256']) and hex64(info['stock_roster_sha256']))
    return info

def seal_text(info,cart):
    validate_binding(info)
    cart=v4(cart);need(cart!=info['world'])
    return f"TLC_NATIVE_PLAYER_3 {info['world']} {PROFILE} 7 {SOURCE} {ARCHIVE} {PROOF} {PROVENANCE} {cart}\n"

def properties(info):
    """Data only; this list does not contain armed=true or any route activation."""
    validate_binding(info)
    return {'exportSchema':str(SCHEMA),'exportSource':SOURCE,'exportArchive':ARCHIVE,'exportProof':PROOF,
            'exportProvenance':PROVENANCE,'stockRosterSha256':info['stock_roster_sha256'],
            'stockRouteProofSource':SOURCE,'stockRouteProofArchive':ARCHIVE,
            'stockRouteProofProvenance':PROVENANCE}

def active(*_args,**_kwargs):
    raise ValueError('stock7 owner/player activation held')
