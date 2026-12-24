"""Locked new same-run 64 inventory and native third-cold export. No old authority."""
import os
import shutil
import seed_export as e
import seed_export11_canonical as canonical
import ground64_export_contract as ground64
import joint_inventory as capture

ACTIVATION=False
def observed(label,world):
    try: result=capture.inspect(world)
    except ValueError: raise e.Refused('ground64_inventory_hold') from None
    files,dirs,masks=result
    print('TLC_GROUND64_INVENTORY mode='+label+' files='+str(files)+' dirs='+str(dirs)+' '+ ' '.join(t+'='+format(masks[t],'07x') for t in capture.TYPES)+' players=0 export=0 release=0',flush=True)
    return result

def after_proofs(*,runner,authority,lab,nonce,java,d,mods,host,lib,entries,source,cold,original,expected):
    e.need(ACTIVATION and runner is not None and runner.export_authorized(authority,lab)
      and os.environ.get('TLC_UNIFIED_GROUND64_EXPORT')=='yes','ground64_export_hold')
    q=runner;schema=ground64.SCHEMA
    e.need(q.stage=='final' and lab.is_absolute() and lab.resolve()==lab and source.parent==lab
        and cold.parent==lab/'cold' and source!=cold,'owned_proof_scope')
    e.need(q.inventory(source)==original,'source_unchanged')
    q.check_runtime(source,host,lib,entries,'union');q.check_runtime(cold,host,lib,entries,'union')
    e.markers(source,expected,schema=schema);e.markers(cold,expected,schema=schema)
    raw=e.secure_read(source/'unified-private.log',q.MAX_LOG)
    e.need(q.parse(raw,0,'seed','union') is not None,'seed_native_proof')
    cold_sha=canonical.cold_receipt(cold,expected,schema=schema)
    seed_inv=observed('seed',source/e.WORLD);cold_inv=observed('cold',cold/e.WORLD)
    print('TLC_GROUND64_COLD_MARKERS sha256='+cold_sha+' players=0 release=0',flush=True)
    e.need(seed_inv==ground64.expected() and cold_inv==ground64.expected(True),'ground64_inventory_hold')
    donor=lab/'canonical-donor'
    planned=canonical.prepare_canonical(source,original,donor,expected,schema=schema)
    candidate,candidate_index=source,original
    receipt=None
    if planned is not None:
        candidate_index,receipt=planned;candidate=donor
    # Always separate third native cold, even when source needs no normalization.
    parent=lab/'canonical-cold';parent.mkdir(mode=0o700)
    derived=q.mk(parent,nonce,d,mods,host,'cold','union',entries)
    q.check_runtime(derived,host,lib,entries,'union')
    shutil.copytree(candidate/q.WORLD,derived/q.WORLD)
    e.need(q.inventory(derived)==candidate_index,'canonical_clone')
    for n,raw in expected.items():q.r.exclusive(derived/n,raw)
    e.markers(derived,expected,schema=schema)
    q.run(derived,nonce,java,'cold','union')
    for root in (derived,source,cold):q.check_runtime(root,host,lib,entries,'union')
    e.need(q.inventory(source)==original and q.inventory(candidate)==candidate_index,'canonical_source_changed')
    q.inventory(derived);e.markers(derived,expected,schema=schema);e.markers(cold,expected,schema=schema)
    third_sha=canonical.cold_receipt(derived,expected,schema=schema)
    third_inv=observed('third_cold',derived/e.WORLD)
    try:fields=ground64.fields(os.environ['TLC_UNIFIED_CORE_SOURCE'],os.environ['GITHUB_RUN_ID'],seed_inv,cold_inv,third_inv,cold_sha,third_sha)
    except ValueError:raise e.Refused('ground64_third_cold_roster') from None
    context=None
    if planned is not None:
        e.need(canonical.verify_canonical(source,original,donor,candidate_index,expected,schema=schema)==receipt,'canonical_receipt')
        context=(source,original,cold,receipt,third_sha)
    print('TLC_GROUND64_THIRD_COLD same_roster=1 native=1 pages='+str(0 if receipt is None else len(receipt['pages']))+' markers_sha256='+third_sha+' players=0 release=0',flush=True)
    e.need(all(q.digest(q.B/n)==pin for n,pin in q.STOCK_PINS.items()) and q.digest(q.JAVA)==q.JAVA_PIN
      and q.digest(q.META)==q.META_PIN and q.digest(q.TRANSIT)==q.TRANSIT_PIN,'source_pin')
    e.need(q.digest(q.ROOT/'tests/ground-speed-64-native/src/main/java/GroundPlan.java')==ground64.GROUND_PLAN_SHA256,'ground64_plan')
    proof=e.export_ground64(source=candidate,cold=derived,original=candidate_index,expected_markers=expected,
      destination=lab/'seed-export',source_commit=os.environ['TLC_UNIFIED_CORE_SOURCE'],source_run=os.environ['GITHUB_RUN_ID'],
      ground64_fields=fields,ground64_first_cold=cold,canonical_context=context)
    e.need(proof['schema']==schema and proof['stations']==11 and proof['sable_bodies']==3 and proof['marker_files']==9
          and proof['players']==proof['clients']==proof['routes']==0 and not proof['player_release'] and ground64.valid(proof),'ground64_export_proof')
    return proof
