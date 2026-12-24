"""Conditional schema2 canonical donor. Original source never modified.
No native execution entrypoint. Export caller must run third exact cold clone.
"""
import importlib.util
import sys
import re
from pathlib import Path
import seed_export as e
from parse_closed import parse,MAX_LOG

def canonical_algorithm():
    # Identical approved V6 page algorithm. Only live_signature/canonical_page.
    p=e.ROOT/'tests/naval-player-host/naval_sable_canonical.py'
    e.need(e.sha(p.read_bytes())=='aa9f6fc0bbdda79879ef17547435d1a1c6eb85e22aa218cbf8567d9429377a3e','canonical_pin')
    validator=e.pinned_naval()
    spec=importlib.util.spec_from_file_location('unified_eleven_pinned_sable_canonical',p)
    module=importlib.util.module_from_spec(spec);saved=sys.modules.get('naval_world_gate')
    sys.modules['naval_world_gate']=validator
    try:spec.loader.exec_module(module)
    finally:
        if saved is None:del sys.modules['naval_world_gate']
        else:sys.modules['naval_world_gate']=saved
    return module,validator

def canonical_bytes(raw,n,algorithm,validator,*,schema=2):
    fam=e.family(n,False,schema=schema);e.need(fam in ('slvlr','slvls'),'canonical_family')
    try:
        cleaned,receipt=algorithm.canonical_page(raw,fam)
        count,clean=validator.verify_page(cleaned,fam)
    except validator.Refused:raise e.Refused('canonical_format') from None
    e.need(receipt['before_sha256']==e.sha(raw) and receipt['after_sha256']==e.sha(cleaned)
        and receipt['bytes']==len(raw)==len(cleaned) and receipt['records']==count
        and receipt['zeroed_nonzero_bytes']>0 and clean,'canonical_proof')
    return cleaned,receipt
def scan_source(source,original,expected,*,schema=2):
    stale={};before,dirs=e.scan(source/e.WORLD,original,schema=schema,marker_data=expected,stale=stale)
    return before,dirs,stale
def canonical_plan(source,original,expected,*,schema=2):
    e.need(source.is_absolute() and source.resolve()==source,'canonical_source')
    e.markers(source,expected,schema=schema)
    before,dirs,stale=scan_source(source,original,expected,schema=schema)
    algorithm,validator=canonical_algorithm()
    wanted=dict(original);receipts={}
    for n,item in sorted(stale.items()):
        raw=e.secure_read(source/e.WORLD/n)
        e.need(item=={'bytes':len(raw),'sha256':e.sha(raw)},'canonical_source_changed')
        _,proof=canonical_bytes(raw,n,algorithm,validator,schema=schema);receipts[n]=proof;wanted[n]=proof['after_sha256']
    e.need(scan_source(source,original,expected,schema=schema)==(before,dirs,stale),'canonical_source_changed')
    return before,dirs,wanted,receipts
def verify_canonical(source,original,donor,donor_index,expected,*,schema=2):
    before,dirs,wanted,receipts=canonical_plan(source,original,expected,schema=schema)
    e.need(receipts and donor_index==wanted,'canonical_inventory')
    # Strict scan of cleaned donor re-proves all 3 UUID/slot/pointer/occupancy
    # identities. Original stale scan verified the same roster before cleaning.
    after,donor_dirs=e.scan(donor/e.WORLD,donor_index,schema=schema,marker_data=expected)
    e.need(donor_dirs==dirs and set(after)==set(before),'canonical_inventory')
    algorithm,validator=canonical_algorithm()
    for n,proof in receipts.items():
        raw=e.secure_read(source/e.WORLD/n);cleaned,again=canonical_bytes(raw,n,algorithm,validator,schema=schema)
        e.need(again==proof and e.secure_read(donor/e.WORLD/n)==cleaned,'canonical_live_changed')
    e.markers(donor,expected,schema=schema);e.markers(source,expected,schema=schema)
    e.need(scan_source(source,original,expected,schema=schema)==(before,dirs,{n:before[n] for n in receipts}),'canonical_source_changed')
    return {'original_inventory_sha256':e.sha(e.json_bytes(original)),'pages':receipts}
def prepare_canonical(source,original,donor,expected,*,schema=2):
    """Separate donor, never start it. Only a fresh execution clone can pass.
    Returns None if direct source already fully clean.
    """
    before,dirs,wanted,receipts=canonical_plan(source,original,expected,schema=schema)
    if not receipts:return None
    e.need(donor.is_absolute() and donor.resolve()==donor and not donor.exists()
         and not donor.is_relative_to(source) and not source.is_relative_to(donor),'canonical_target')
    donor.mkdir(mode=0o700);(donor/e.WORLD).mkdir(mode=0o700)
    algorithm,validator=canonical_algorithm()
    for n in sorted(dirs):(donor/e.WORLD/n).mkdir(mode=0o700)
    for n,item in sorted(before.items()):
        raw=e.secure_read(source/e.WORLD/n)
        e.need(item=={'bytes':len(raw),'sha256':e.sha(raw)},'canonical_source_changed')
        if n in receipts:
            raw,again=canonical_bytes(raw,n,algorithm,validator,schema=schema);e.need(again==receipts[n],'canonical_proof')
        e.need(wanted[n]==e.sha(raw),'canonical_inventory')
        with (donor/e.WORLD/n).open('xb') as f:f.write(raw)
    for n,raw in e.markers(source,expected,schema=schema).items():
        with (donor/n).open('xb') as f:f.write(raw)
    return wanted,verify_canonical(source,original,donor,wanted,expected,schema=schema)

def cold_receipt(cold,expected,*,schema=2):
    # The owned runner has already required actual process exit=0, exact
    # native parser, no lingering group. Reparse only finite marker sequence;
    # neither raw log nor private path is exported.
    raw=e.secure_read(cold/'unified-private.log',MAX_LOG)
    marks=parse(raw,0,'cold','union');e.need(marks is not None,'canonical_cold_proof')
    e.markers(cold,expected,schema=schema)
    return e.sha(e.json_bytes(marks))
def verified_receipt(context,donor,third_cold,donor_index,expected,*,schema=2):
    e.need(type(context) is tuple and len(context)==5,'canonical_context')
    source,original,first_cold,planned,third_marker_sha256=context
    e.need(all(isinstance(p,Path) and p.is_absolute() and p.resolve()==p for p in (source,first_cold,donor,third_cold))
      and len({source,first_cold,donor,third_cold})==4 and not any(a.is_relative_to(b) for a in (source,first_cold,donor,third_cold) for b in (source,first_cold,donor,third_cold) if a!=b),'canonical_cold_scope')
    raw=e.secure_read(source/'unified-private.log',MAX_LOG)
    e.need(parse(raw,0,'seed','union') is not None,'seed_native_proof')
    cold_receipt(first_cold,expected,schema=schema)
    receipt=verify_canonical(source,original,donor,donor_index,expected,schema=schema)
    e.need(receipt==planned and type(third_marker_sha256) is str and re.fullmatch(r'[a-f0-9]{64}',third_marker_sha256)
           and cold_receipt(third_cold,expected,schema=schema)==third_marker_sha256,'canonical_cold_proof')
    return dict(receipt,third_cold_markers_sha256=third_marker_sha256)
