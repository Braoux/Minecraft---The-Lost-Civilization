"""LOCKED joint one-shot adapter, not an entrypoint or workflow.
Only a reviewed exact native runner after both actual seed/cold passes may
invoke this helper. Historical eleven exporter never activates this lineage.
"""
import os
import shutil
from pathlib import Path
import seed_export as e
import seed_export11_canonical as canonical
import joint_export_contract as joint
import joint_inventory as capture

ACTIVATION=False

def after_proofs(*,runner,authority,lab,nonce,java,d,mods,host,lib,entries,source,cold,original,expected):
    # No env-only activation. Future source + sole-workflow review required.
    e.need(ACTIVATION and runner is not None and runner.export_authorized(authority,lab)
      and os.environ.get('TLC_UNIFIED_JOINT_EXPORT')=='yes','joint_export_hold')
    q=runner
    e.need(q.stage=='final' and lab.is_absolute() and lab.resolve()==lab and source.parent==lab
        and cold.parent==lab/'cold' and source!=cold,'owned_proof_scope')
    e.need(q.inventory(source)==original,'source_unchanged')
    q.check_runtime(source,host,lib,entries,'union');q.check_runtime(cold,host,lib,entries,'union')
    e.markers(source,expected,schema=joint.SCHEMA);e.markers(cold,expected,schema=joint.SCHEMA)
    # Both earlier run() calls already validated real process exit and marker sequence.
    raw=e.secure_read(source/'unified-private.log',q.MAX_LOG)
    e.need(q.parse(raw,0,'seed','union') is not None,'seed_native_proof')
    e.need(canonical.cold_receipt(cold,expected,schema=joint.SCHEMA)==joint.COLD_MARKERS_SHA256,'joint_cold_marker')
    e.need(capture.inspect(source/e.WORLD)==(joint.SEED_FILES,joint.SEED_DIRS,joint.SEED_MASKS),'joint_seed_inventory')
    e.need(capture.inspect(cold/e.WORLD)==(joint.COLD_FILES,joint.COLD_DIRS,joint.COLD_MASKS),'joint_cold_inventory')
    donor=lab/'canonical-donor'
    planned=canonical.prepare_canonical(source,original,donor,expected,schema=joint.SCHEMA)
    candidate,candidate_cold,candidate_index,context=source,cold,original,None
    if planned is not None:
        donor_index,receipt=planned
        # The donor itself is never executed. Third exact native cold only in
        # a separate owned clone, no source changes or invented witnesses.
        parent=lab/'canonical-cold';parent.mkdir(mode=0o700)
        derived=q.mk(parent,nonce,d,mods,host,'cold','union',entries)
        q.check_runtime(derived,host,lib,entries,'union')
        shutil.copytree(donor/q.WORLD,derived/q.WORLD)
        e.need(q.inventory(derived)==donor_index,'canonical_clone')
        for n,raw in expected.items():q.r.exclusive(derived/n,raw)
        e.markers(derived,expected,schema=joint.SCHEMA)
        q.run(derived,nonce,java,'cold','union') # actual parser + process exit, same isolation as original
        q.check_runtime(derived,host,lib,entries,'union')
        q.check_runtime(source,host,lib,entries,'union');q.check_runtime(cold,host,lib,entries,'union')
        e.need(q.inventory(source)==original and q.inventory(donor)==donor_index,'canonical_source_changed')
        q.inventory(derived);e.markers(derived,expected,schema=joint.SCHEMA);e.markers(cold,expected,schema=joint.SCHEMA)
        e.need(canonical.verify_canonical(source,original,donor,donor_index,expected,schema=joint.SCHEMA)==receipt,'canonical_receipt')
        cold_sha=canonical.cold_receipt(derived,expected,schema=joint.SCHEMA)
        files,dirs,masks=capture.inspect(derived/e.WORLD)
        e.need(cold_sha==joint.COLD_MARKERS_SHA256 and masks==joint.COLD_MASKS,'joint_third_cold_roster')
        print(f'TLC_UNIFIED_JOINT_THIRD_COLD files={files} dirs={dirs} same_sable_roster=1 native=1 players=0 release=0',flush=True)
        candidate,candidate_cold,candidate_index,context=donor,derived,donor_index,(source,original,cold,receipt,cold_sha)
        print('TLC_UNIFIED_EXPORT_JOINT_CANONICAL_COLD pages='+str(len(receipt['pages']))+' native=1 source_unchanged=1 release=0',flush=True)
    e.need(all(q.digest(q.B/n)==pin for n,pin in q.STOCK_PINS.items()) and q.digest(q.JAVA)==q.JAVA_PIN
      and q.digest(q.META)==q.META_PIN and q.digest(q.TRANSIT)==q.TRANSIT_PIN,'source_pin')
    proof=e.export_joint(source=candidate,cold=candidate_cold,original=candidate_index,expected_markers=expected,
      destination=lab/'seed-export',source_commit=os.environ['TLC_UNIFIED_CORE_SOURCE'],source_run=os.environ['GITHUB_RUN_ID'],canonical_context=context)
    e.need(proof['schema']==joint.SCHEMA and proof['stations']==11 and proof['sable_bodies']==3 and proof['marker_files']==9
          and proof['players']==proof['clients']==proof['routes']==0 and not proof['player_release'],'joint_export_proof')
    return proof
