"""Schema5 ground64 candidate. Actual independently retrieved schema5 receipt; not release approval.
Never borrow schema4 32-RPM authority. Exact hosted artifact and strict independent importer verified; build/owner approval stays separately unset.
"""
import seed_import_ground64 as importer
import smoke_build as stable
SCHEMA=5
SOURCE='9db30402e9539ae92463231c18591e5ab4d6893c'
RUN='51605554455'
PROOF='317532bdbe473a2fd0d2762785aaee9c52d9968f4464ec03e9eb1dd894482ecd'
ARCHIVE='af993b2c8a2cd8c7a2d05ae11ec18f69757cf56d7140c55ab77765198df741b3'
MANIFEST='1d5999d5782ba89d4c6404cce8c56afebbebabb9ed64753061b13d08eab008ae'
WORLD_FILES=160
DIRECTORY_COUNT=59
NORMALIZATION_PAGES=6
def candidate():
    if any(v is None for v in (SOURCE,RUN,PROOF,ARCHIVE,MANIFEST,WORLD_FILES,DIRECTORY_COUNT,NORMALIZATION_PAGES)):return None
    return {'proof_sha256':PROOF,'source_commit':SOURCE,'source_run':RUN,'schema':SCHEMA,'stations':11}
def exact(expected):
    return candidate() is not None and type(expected) is dict and expected==candidate() and type(expected.get('schema')) is int and type(expected.get('stations')) is int
def proof_receipt(raw,expected):
    stable.need(exact(expected),'stock_ground64_receipt_hold')
    p=importer.proof_receipt(raw,expected)
    stable.need(p['archive_sha256']==ARCHIVE and p['manifest_sha256']==MANIFEST and p['canonical_cold'] is True
        and p['normalization_pages']==NORMALIZATION_PAGES and p['world_files']==WORLD_FILES and p['directory_count']==DIRECTORY_COUNT
        and p['ground_variant']=='64rpm' and p['ground_plan_sha256']=='8145a46416e81d293873122e53d8f2baf439619e35a76ecc57bd78bf0f5e9059','stock_ground64_receipt')
    return p
def extract_seed(archive,raw,world,expected):
    proof_receipt(raw,expected)
    return importer.extract_seed(archive,raw,world,expected)
def lineage(info):
    schema=info.get('export_schema');source=info.get('export_commit');run=info.get('export_run');proof=info.get('export_proof_sha256')
    stable.need(candidate() is not None and type(schema) is int and (schema,source,run,proof)==(SCHEMA,SOURCE,RUN,PROOF),'stock_ground64_lineage_hold')
    return str(schema),source,run,proof
def seal_text(world,cart,receipt,proof_sha256):
    schema,source,run,proof=lineage({'export_schema':receipt['schema'],'export_commit':receipt['source_commit'],'export_run':receipt['source_run'],'export_proof_sha256':proof_sha256})
    return f'TLC_NATIVE_PLAYER_2 {stable.v4(world)} {stable.PROFILE} {schema} {source} {run} {proof} {stable.v4(cart)}\n'
