"""Private schema7 archive for the new joint ground64 geometry, not a release.
No historical schema6 export or import is called. Derive reviewed exact
exporter bytes, preserving its original format, canonical and native gates.
"""
import run_joint_ground64 as v
from pathlib import Path
import sys
import types

HERE=v.HERE
EXPORT_SHA='8b9c8b51ccc8f274759e8a086522459481ad095e68e68de4c38a5395d830f5d5'
RUNNER_SHA='2c674364d158be6aa882e3dee94d2093b2f5091cef1de1afdc216a4e4813d3d8'
DERIVED_RUNNER_SHA='27dde8fd81ab4010090e1b27006974daeefcd5705d6e01625f37fa46a974879b'

def derive():
    v.exact(HERE/'run_joint_ground64.py',RUNNER_SHA)
    v.need(v.digest(v.derive())==DERIVED_RUNNER_SHA)
    raw=v.exact(HERE/'export_joint_seed.py',EXPORT_SHA)
    raw=v.once(raw,b"tlc-crew-joint407-[a-z0-9_]{8}",b"tlc-joint64-407-[a-z0-9_]{8}")
    raw=v.once(raw,b"==(1,False,0,0,12,4,29)",b"==(2,False,0,0,12,4,29)")
    raw=v.once(raw,b"proof['runner_sha256']==q.sha(HERE/'run_joint_local.py')",b"proof['runner_sha256']=='"+RUNNER_SHA.encode()+b"'")
    raw=v.once(raw,b"    roots=[]\n",b"""    need(proof['variant']=='joint_crew_airship_ground64_v1' and proof['archive_schema'] is None and proof['ground_target_rpm']==64 and proof['ground_plan_sha256']=='"""+v.PLAN_SHA.encode()+b"""' and proof['parent_runner_sha256']==q.sha(HERE/'run_joint_local.py') and proof['derived_runner_sha256']=='"""+DERIVED_RUNNER_SHA.encode()+b"""','ground64_scope')
    jar=base/'tlc-unified-crew-airship-ground64-proof.jar'
    need(jar.is_file() and jar.resolve()==jar and q.sha(jar)==proof['compiled_jar_prelaunch_sha256'],'ground64_jar')
    roots=[]
""")
    raw=v.once(raw,b"need(root.is_dir() and root.resolve()==root,'root');nonce=",b"need(root.is_dir() and root.resolve()==root and q.sha(root/'mods'/jar.name)==proof['compiled_jar_prelaunch_sha256'],'root');nonce=")
    raw=v.once(raw,b"output=base/'seed-export-v6'",b"output=base/'seed-export-v7'")
    raw=v.once(raw,b"'schema':6,'kind':'closed synthetic crew-airship common seed candidate only','fixture':'joint_crew_airship_v1'",b"'schema':7,'kind':'closed synthetic crew-airship ground64 common seed candidate only','fixture':'joint_crew_airship_ground64_v1','ground_target_rpm':64,'ground_plan_sha256':proof['ground_plan_sha256'],'derived_runner_sha256':proof['derived_runner_sha256'],'compiled_jar_prelaunch_sha256':proof['compiled_jar_prelaunch_sha256']")
    raw=v.once(raw,b"result={'schema':6,",b"result={'schema':7,'fixture':'joint_crew_airship_ground64_v1','ground_target_rpm':64,'geometry_only':True,")
    raw=v.once(raw,b"    if receipt:\n",b"    need(bool(receipt),'canonical_pages_required')\n    if receipt:\n")
    raw=v.once(raw,b"jar=base/'tlc-unified-crew-airship-proof.jar';need(jar.is_file() and q.sha(jar)==q.sha(source/'mods'/jar.name)==q.sha(cold/'mods'/jar.name),'proof_jar')",b"jar=base/'tlc-unified-crew-airship-ground64-proof.jar';need(jar.is_file() and q.sha(jar)==q.sha(source/'mods'/jar.name)==q.sha(cold/'mods'/jar.name)==proof['compiled_jar_prelaunch_sha256'],'proof_jar')")
    raw=v.once(raw,b"q.run(third,nonce,'cold',jdk,common,cleanup,budget);need(q.receipts(third)==marks",b"need(q.sha(third/'mods'/jar.name)==proof['compiled_jar_prelaunch_sha256'],'third_jar');q.run(third,nonce,'cold',jdk,common,cleanup,budget);need(q.sha(third/'mods'/jar.name)==q.sha(jar)==proof['compiled_jar_prelaunch_sha256'],'third_jar');need(q.receipts(third)==marks")
    raw=v.once(raw,b"TLC_CREW_JOINT_EXPORT_PASS ",b"TLC_CREW_JOINT_GROUND64_EXPORT_PASS ")
    return raw

def module(name='export_ground64_derived'):
    # Force exact parent runner bytes (rather than a .pyc) before deriving export.
    parent=v.exact(HERE/'run_joint_local.py',v.PARENT_SHA)
    runtime=types.ModuleType('run_joint_local');runtime.__file__=str(HERE/'run_joint_local.py')
    v.need('run_joint_local' not in sys.modules)
    sys.modules['run_joint_local']=runtime
    exec(compile(parent,runtime.__file__,'exec'),runtime.__dict__)
    raw=derive();m=types.ModuleType(name);m.__file__=str(Path(__file__).resolve())
    exec(compile(raw,'<exact joint ground64 exporter>','exec'),m.__dict__)
    return m

if __name__=='__main__':module('__main__')
