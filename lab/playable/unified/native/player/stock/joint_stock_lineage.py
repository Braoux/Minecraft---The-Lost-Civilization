"""Exact independently imported 32-RPM joint archive candidate; not approval.

The 64-RPM ground and newer air variants require a different exact receipt.
Stable owner and historical schema2 importer are untouched.
"""
import seed_import_joint as importer
import smoke_build as stable
SOURCE='5c1a755d33a237cac77b11d4da1ac48c44dc657e'
RUN='51602114139'
PROOF='c834323fa9138fac365416c73a93670aa864466ec360e181a3c7e2d1bb45c23b'
ARCHIVE='86608a3a2e977e18068f20b98ab04c416021bd5084014b72cb170d47c2efe01f'
MANIFEST='ef1a9f4f0e638baed5eaa24e33777fba85acc1025ae8c40a1d7b210da65133d3'
SCHEMA=4
def candidate():
    return {'proof_sha256':PROOF,'source_commit':SOURCE,'source_run':RUN,'schema':SCHEMA,'stations':11}
def exact(expected):
    return type(expected) is dict and expected==candidate() and type(expected.get('schema')) is int and type(expected.get('stations')) is int
def proof_receipt(raw,expected):
    stable.need(exact(expected),'stock_joint_receipt')
    p=importer.proof_receipt(raw,expected)
    stable.need(p['archive_sha256']==ARCHIVE and p['manifest_sha256']==MANIFEST and p['canonical_cold'] is True and p['normalization_pages']==6 and p['world_files']==160 and p['directory_count']==59,'stock_joint_receipt')
    return p
def extract_seed(archive,raw,world,expected):
    proof_receipt(raw,expected)
    return importer.extract_seed(archive,raw,world,expected)
def lineage(info):
    schema=info.get('export_schema');source=info.get('export_commit');run=info.get('export_run');proof=info.get('export_proof_sha256')
    stable.need(type(schema) is int and (schema,source,run,proof)==(SCHEMA,SOURCE,RUN,PROOF),'stock_joint_lineage')
    return str(schema),source,run,proof
def seal_text(world,cart,receipt,proof_sha256):
    schema,source,run,proof=lineage({'export_schema':receipt['schema'],'export_commit':receipt['source_commit'],'export_run':receipt['source_run'],'export_proof_sha256':proof_sha256})
    return f'TLC_NATIVE_PLAYER_2 {stable.v4(world)} {stable.PROFILE} {schema} {source} {run} {proof} {stable.v4(cart)}\n'
