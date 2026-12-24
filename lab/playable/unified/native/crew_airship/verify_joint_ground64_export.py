"""Read-only schema7 audit with a separately bound prelaunch JAR digest.
No game launch. Write only the private provenance sidecar of a new export.
"""
from pathlib import Path
import export_joint_ground64 as g
import run_joint_ground64 as v

HERE=v.HERE
PARENT='e10f9782d64ebe5ac517f85ba1e00915a08b5a0cefe3bd99ab7674278df4be50'

def derive():
    raw=v.exact(HERE/'verify_joint_export.py',PARENT)
    v.need(v.digest(g.derive())=='81886739719763cc07e76724b0fb033b3c738fbe230f5038c141c7d1832fa1d0')
    raw=v.once(raw,b"import run_joint_local as q\nimport export_joint_seed as x",b"import export_joint_ground64 as variant\nx=variant.module()\nq=x.q")
    raw=v.once(raw,b"'test_joint.py','test_export.py')",b"'test_joint.py','test_export.py','run_joint_ground64.py','export_joint_ground64.py','verify_joint_ground64_export.py','test_joint_ground64.py','test_ground64_export.py')")
    raw=v.once(raw,b"    return out\n\ndef expected_manifest",b"""    for rel in ('tests/ground-player-mode/src/main/java/GroundPlan.java','tests/ground-player-mode/src/main/java/GroundWitness.java','tests/ground-speed-64-native/src/main/java/GroundPlan.java','lab/playable/unified/native/player/ground64/ground64_overlay.py','lab/playable/unified/native/GroundStockStation.java'):
        raw=(q.ROOT/rel).read_bytes();need(git('show',commit+':'+rel)==raw,'source_blob');out[rel]=x.digest(raw)
    return out
def expected_manifest""")
    raw=v.once(raw,b"'schema':6,'kind':'closed synthetic crew-airship common seed candidate only','fixture':'joint_crew_airship_v1'",b"'schema':7,'kind':'closed synthetic crew-airship ground64 common seed candidate only','fixture':'joint_crew_airship_ground64_v1','ground_target_rpm':64,'ground_plan_sha256':proof['ground_plan_sha256'],'derived_runner_sha256':proof['derived_runner_sha256'],'compiled_jar_prelaunch_sha256':proof['compiled_jar_prelaunch_sha256']")
    raw=v.once(raw,b"return {'schema':6,'native_seed_cold'",b"return {'schema':7,'fixture':'joint_crew_airship_ground64_v1','ground_target_rpm':64,'geometry_only':True,'native_seed_cold'")
    raw=v.once(raw,b"jar=base/'tlc-unified-crew-airship-proof.jar';jarsha=q.sha(jar);need(all(",b"jar=base/'tlc-unified-crew-airship-ground64-proof.jar';jarsha=q.sha(jar);need(jarsha==proof['compiled_jar_prelaunch_sha256'] and all(")
    raw=v.once(raw,b"folder=base/'seed-export-v6'",b"folder=base/'seed-export-v7'")
    raw=v.once(raw,b"'schema':1,'kind':'schema6 private candidate provenance; no player release'",b"'schema':2,'kind':'schema7 private ground64 candidate provenance; no player release','fixture':'joint_crew_airship_ground64_v1','ground_target_rpm':64,'ground_plan_sha256':proof['ground_plan_sha256'],'derived_runner_sha256':proof['derived_runner_sha256']")
    raw=v.once(raw,b"'compiled_jar_prelaunch_digest_recorded':False",b"'compiled_jar_prelaunch_digest_recorded':True")
    raw=v.once(raw,b"TLC_CREW_JOINT_EXPORT_PROVENANCE_PASS",b"TLC_CREW_JOINT_GROUND64_EXPORT_PROVENANCE_PASS")
    return raw

def main():
    raw=derive()
    exec(compile(raw,'<exact schema7 provenance>','exec'),{'__file__':str(Path(__file__).resolve()),'__name__':'__main__'})

if __name__=='__main__':main()
