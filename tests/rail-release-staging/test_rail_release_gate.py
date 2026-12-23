#!/usr/bin/env python3
"""Pure parser/packaging policy fixtures; no filesystem creation, network, JVM or game."""
import copy,io,json,zipfile,hashlib,stat,contextlib
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
def exercise(g,host_toml,orchestr=None):
 cases=[]
 def ok(name,f):
  assert f(),name;cases.append(name)
 def no(name,f):
  try:f()
  except g.Refused:cases.append(name);return
  raise AssertionError('negative accepted '+name)
 A="11111111-2222-3333-4444-555555555555";B="66666666-7777-8888-9999-aaaaaaaaaaaa"
 marks=[g.PROOF_NS,
 "TLC_RAILSTATION290_PREFLIGHT guards=525 halo=1914 entities=0 attempt=1",
 f"TLC_RAILSTATION290_INSTALL uuid={A} blocks=204 signs=3 halo=1914 outside=1",
 f"TLC_RAILSTATION290_IDLE uuid={A} samples=21 span_ticks=20 cart_tick_span=20 cart_post_span=20",
 "TLC_RAILSTATION290_STIMULUS lever=1 signal=0 rail=0 actor=0",
 f"TLC_RAILSTATION290_START_POWERED uuid={A} lever=1 signal=1 rail=1",
 f"TLC_RAILSTATION290_TRAVEL uuid={A} signed=19.00000 terminal_x=220.50000 midpoint=1 stable=21 span_ticks=20 cart_tick_span=20 cart_post_span=20 ticks=65",
 f"TLC_RAILSTATION290_FOREIGN_REFUSAL uuid={A} foreign={B} preserved=1",
 f"TLC_RAILSTATION290_RESET uuid={A} disarmed=1 admin_reposition=1",
 f"TLC_RAILSTATION290_PASS uuid={A} park_ticks=45 cart_tick_span=44 cart_post_span=44 same_uuid=1 outside=1 players=0 continuous_return=0"]
 def raw(lines):return ("\n".join(lines)+"\n").encode()
 ok("exact proof identity",lambda:g.parse_proof(raw(marks),0)==A)
 for i in range(len(marks)):
  bad=marks.copy();bad.pop(i);no("proof missing "+str(i),lambda:g.parse_proof(raw(bad),0))
 bad=marks.copy();bad[8]=bad[8].replace(A,B);no("reset wrong identity",lambda:g.parse_proof(raw(bad),0))
 bad=marks.copy();bad[7]=bad[7].replace(B,A);no("foreign same identity",lambda:g.parse_proof(raw(bad),0))
 bad=marks.copy();bad[6]=bad[6].replace("19.00000","18.00000");no("movement inconsistent",lambda:g.parse_proof(raw(bad),0))
 no("proof login",lambda:g.parse_proof(raw(marks+["joined the game"]),0))
 no("proof rc",lambda:g.parse_proof(raw(marks),1))
 smoke=[g.SMOKE_NS,f"{g.SMOKE_READY} uuid={A} safety=739 hub=1 players=0",
        f"{g.SMOKE_PASS} uuid={A} idle_samples=21 game_span=20 entity_tick_span=20 entity_post_span=20 clean_saved=1 players=0 player_dispatch=0","Stopping server"]
 ok("smoke exact",lambda:g.parse_smoke(raw(smoke),0,A))
 for i in range(len(smoke)):
  bad=smoke.copy();bad.pop(i);no("smoke missing "+str(i),lambda:g.parse_smoke(raw(bad),0,A))
 bad=smoke.copy();bad[2]=bad[2].replace(A,B);no("smoke identity",lambda:g.parse_smoke(raw(bad),0,A))
 bad=smoke.copy();bad[2]=bad[2].replace("idle_samples=21","idle_samples=20");no("smoke counts",lambda:g.parse_smoke(raw(bad),0,A))
 no("smoke real player",lambda:g.parse_smoke(raw(smoke+["joined the game"]),0,A))
 no("smoke normal ready",lambda:g.parse_smoke(raw(smoke+["TLC_RAIL_PLAYER_HOST_READY"]),0,A))
 no("smoke rc",lambda:g.parse_smoke(raw(smoke),124,A))
 for n in ("level.dat","session.lock","region/r.0.-1.mca","DIM1/poi/r.0.0.mca","data/sable.dat",g.SERVERCONFIG_NOTICE,*g.PACK):
  ok("allowed world "+n,lambda n=n:g.world_allowed(n))
 for n in ("../escape","a/../../escape","C:/secret","playerdata/a.dat","foo/advancements/a.json","region/CON.mca","a/COM1.txt","world/trailing.","logs/latest.log"):
  no("unsafe name "+n,lambda n=n:g.safe_name(n))
 for n in ("usercache.json","whitelist.json","world/secret.txt","data/player-secret.dat","dimensions/some/mod/region/r.0.0.mca","region/r.x.0.mca","datapacks/other/pack.mcmeta"):
  try:accepted=g.world_allowed(n)
  except g.Refused:accepted=False
  assert accepted is False;cases.append("unapproved world "+n)
 sample={"tlc-rail-station-290/level.dat":b'synthetic test only',".attempt-consumed":b'exact marker'}
 blob=g.archive_bytes(sample)
 ok("archive deterministic",lambda:g.archive_bytes(sample)==blob and g.verify_archive(blob,sample))
 no("archive changed expected member",lambda:g.verify_archive(blob,{**sample,".attempt-consumed":b'changed'}))
 no("archive unsafe path",lambda:g.archive_bytes({"../x":b'bad'}))
 # Host JAR policy synthetic binary headers only, NEVER a compiled class proof.
 cls=bytes.fromhex("cafebabe000000410001")
 raw_members={"META-INF/neoforge.mods.toml":host_toml,"fr/tlc/playlab/RailStationPlayerHost.class":cls,"fr/tlc/playlab/ResetWindow.class":cls}
 h=g.archive_bytes(raw_members)
 ok("host container policy",lambda:len(g.validate_host_jar(h))==64)
 no("proof jar member refused",lambda:g.validate_host_jar(g.archive_bytes({**raw_members,"fr/tlc/proof/RailStationNativeProof.class":cls})))
 no("wrong host metadata refused",lambda:g.validate_host_jar(g.archive_bytes({**raw_members,"META-INF/neoforge.mods.toml":b''})))
 no("class magic refused",lambda:g.validate_host_jar(g.archive_bytes({**raw_members,"fr/tlc/playlab/ResetWindow.class":b'not class'})))
 # Poll-budget tests: fwalk opens a directory fd; count all dirs and
 # files, no-follow stat entry types, fail traversal and rename errors.
 world=Path("/synthetic-world")
 def st_file(size=1,nlink=1):return SimpleNamespace(st_mode=stat.S_IFREG,st_nlink=nlink,st_size=size)
 def st_dir():return SimpleNamespace(st_mode=stat.S_IFDIR,st_nlink=1,st_size=0)
 def st_link():return SimpleNamespace(st_mode=stat.S_IFLNK,st_nlink=1,st_size=0)
 def walk(rows):
  return lambda *_a,**_k:iter(rows)
 def poll(rows,entries,checker,**limits):
  def st(name,**_kwargs):
   value=entries[name]
   if isinstance(value,Exception):raise value
   return value
  with patch.object(Path,"resolve",lambda self:self),patch.object(Path,"is_dir",lambda self:True),patch.object(Path,"is_symlink",lambda self:False),patch.object(g.os,"fwalk",walk(rows)),patch.object(g.os,"stat",st):
   with (patch.multiple(g,**limits) if limits else contextlib.nullcontext()):checker()
 rows=[("/synthetic-world",["region"],["level.dat"],9)]
 entries={"region":st_dir(),"level.dat":st_file()}
 poll(rows,entries,lambda:ok("bounded metadata poll",lambda:g.world_budget(world)==1))
 poll(rows,{**entries,"region":st_link()},lambda:no("directory link refused",lambda:g.world_budget(world)))
 poll(rows,{**entries,"level.dat":st_link()},lambda:no("file link refused",lambda:g.world_budget(world)))
 poll(rows,{**entries,"level.dat":st_file(nlink=2)},lambda:no("hard link refused",lambda:g.world_budget(world)))
 poll(rows,{**entries,"level.dat":st_file(size=65<<20)},lambda:no("per-file cap",lambda:g.world_budget(world)))
 poll(rows,entries,lambda:no("directory included in cap",lambda:g.world_budget(world)),MAX_WORLD_ENTRIES=1)
 poll(rows,entries,lambda:no("aggregate cap",lambda:g.world_budget(world)),CAP=0)
 poll(rows,{**entries,"level.dat":FileNotFoundError()},lambda:no("entry race refuses",lambda:g.world_budget(world)))
 def errwalk(_root,**kw):kw["onerror"](PermissionError("raw-secret"));return iter(())
 with patch.object(Path,"resolve",lambda self:self),patch.object(Path,"is_dir",lambda self:True),patch.object(Path,"is_symlink",lambda self:False),patch.object(g.os,"fwalk",errwalk):
  no("traversal errors refuse",lambda:g.world_budget(world))
 # Stage A exact mod directory set after B, including broken links.
 mods=Path("/synthetic-source/mods");content=b"known";name="proof.jar"
 stage={"source":mods.parent,"source_mod_pins":{str(mods/name):g.sha(content)}}
 def mods_case(items,source_read,test):
  with patch.object(Path,"resolve",lambda self:self),patch.object(Path,"is_dir",lambda self:True),patch.object(Path,"is_symlink",lambda self:False),patch.object(Path,"iterdir",lambda self:iter(items)),patch.object(g,"secure_read",source_read):
   test()
 mods_case([mods/name],lambda p:content,lambda:ok("source mod exact set",lambda:g.verify_source_mod_set(stage)))
 mods_case([mods/name,mods/"extra-broken-link"],lambda p:content,lambda:no("source extra link/set refused",lambda:g.verify_source_mod_set(stage)))
 mods_case([mods/name],lambda p:b"changed",lambda:no("source mod hash changed",lambda:g.verify_source_mod_set(stage)))
 def refuse_read(_p):raise g.Refused("FILE_LINK")
 mods_case([mods/name],refuse_read,lambda:no("source matching-name broken link refused",lambda:g.verify_source_mod_set(stage)))
 for n in (".rail-player-host-seal",".host-disabled",".hub-pending",".safety-pending",".reset-pending"):
  with patch.object(Path,"exists",lambda self:False),patch.object(Path,"is_symlink",lambda self:self.name==n):
   no("broken pending/disabled/normal seal refused "+n,lambda:g.refuse_smoke_pending(world))
 with patch.object(Path,"exists",lambda self:False),patch.object(Path,"is_symlink",lambda self:False):
  ok("no pending journals",lambda:g.refuse_smoke_pending(world))
 if orchestr is not None:
  buf=io.StringIO()
  def fail(*_args,**_kwargs):raise RuntimeError("PRIVATE_RAW_TRACEBACK")
  with patch.object(orchestr["os"],"umask") as mask,patch.dict(orchestr,{"_orchestrate":fail}),contextlib.redirect_stderr(buf):
   try:orchestr["orchestrate"](None,None,None,None,None);raise AssertionError("wrapper allowed failure")
   except SystemExit as exc:assert exc.code==2
   mask.assert_called_once_with(0o077)
  assert buf.getvalue()=="TLC_RAIL318_NOT_PROVEN reason=UNCLASSIFIED_REFUSAL stage=entry\n";cases.append("orchestrate umask and fixed failure")
  # No raw exception or path leaks. Exact fixed stage plus reason only.
  old_stage=g.DIAG_STAGE
  try:
   with contextlib.redirect_stdout(io.StringIO()):g.phase("A_POST_PAYLOAD")
   ok("fixed typed reason",lambda:orchestr["fixed_failure"](g.Refused("WORLD_UNKNOWN_SUBLEVELS"))=="TLC_RAIL318_NOT_PROVEN reason=WORLD_UNKNOWN_SUBLEVELS stage=A_POST_PAYLOAD")
   ok("unknown raw exception redacted",lambda:orchestr["fixed_failure"](g.Refused("/private/path"))=="TLC_RAIL318_NOT_PROVEN reason=UNCLASSIFIED_REFUSAL stage=A_POST_PAYLOAD")
   ok("wrong exception type redacted",lambda:orchestr["fixed_failure"](ValueError("WORLD_UNKNOWN_SUBLEVELS"))=="TLC_RAIL318_NOT_PROVEN reason=UNCLASSIFIED_REFUSAL stage=A_POST_PAYLOAD")
   no("arbitrary stage refused",lambda:g.phase("/private/path"))
   ok("fixed world classification",lambda:g.unknown_world_reason("sublevels/unknown.secret")=="WORLD_UNKNOWN_SUBLEVELS" and g.unknown_world_reason("private/path")=="WORLD_UNKNOWN_OTHER")
   ok("unknown family still refused",lambda:not g.world_allowed("sublevels/r.1.0.slvlr"))
  finally:g.DIAG_STAGE=old_stage
 # Generated notice exact bytes pin: no source text redistributed in synthetic test.
 ok("notice pin metadata",lambda:g.SERVERCONFIG_NOTICE_BYTES==469 and g.SERVERCONFIG_NOTICE_SHA=="b1022ab932f8f0ea0cf78d9f312e95b85a4f96f59ca430e63f9a435e512d1186")
 ok("unknown text still refused",lambda:not g.world_allowed("serverconfig/other.txt") and not g.world_allowed("serverconfig/readme.txt.bak") and not g.world_allowed("serverconfig/README.txt"))
 no("wrong length notice",lambda:g.verify_world_member(g.SERVERCONFIG_NOTICE,b"x"))
 no("same length wrong notice digest",lambda:g.verify_world_member(g.SERVERCONFIG_NOTICE,b"x"*469))
 with patch.object(g,"sha",lambda _b:g.SERVERCONFIG_NOTICE_SHA):
  ok("notice length and digest exact synthetic",lambda:g.verify_world_member(g.SERVERCONFIG_NOTICE,b"x"*469))
  no("notice length independently required",lambda:g.verify_world_member(g.SERVERCONFIG_NOTICE,b"x"*468))
 for name in ("serverconfig/create-server.toml","serverconfig/neoforge-server.toml","serverconfig/custom.toml","DIM-1/serverconfig/create-server.toml","DIM1/serverconfig/create-server.toml"):
  ok("per-world TOML path refused "+name,lambda name=name:not g.world_allowed(name))
  for content in (b"",b"enabled = true",b'api_key="abc"',b'token="foo"'):
   no("per-world TOML bytes refused "+name,lambda name=name,content=content:g.verify_world_member(name,content))
 # Exact empty Sable page policy; baseline files are generated, never exported.
 page=bytes(4096)
 ok("real empty page digest",lambda:g.sha(page)==g.EMPTY_SABLE_PAGE_SHA)
 for name in sorted(g.EMPTY_SABLE_PAGE_PATHS):
  ok("exact empty page accepted",lambda name=name:g.verify_world_member(name,page))
 for name in ("sublevels/r.1.0.slvlr","sublevels/r.-0.0.slvlr","sublevels/r.0.0.SLVLR",
              "DIM1/sublevels/r.0.0.slvlr","sublevels/r.0.0.slvlr.old","sublevels/extra.slvlr"):
  no("unreviewed Sable page path",lambda name=name:g.verify_world_member(name,page))
 for bad in (b"",page[:-1],page+bytes(1),bytes([1])+page[1:],page[:-1]+bytes([1])):
  no("nonempty or wrong length Sable page",lambda bad=bad:g.verify_world_member("sublevels/r.0.0.slvlr",bad))
 approved={"level.dat":b"synthetic",**{n:page for n in g.EMPTY_SABLE_PAGE_PATHS}}
 with patch.object(g,"proof_markers",return_value={}),patch.object(g,"collect_world",return_value=approved.copy()):
  ok("no Sable index exported",lambda:g.source_payload(Path("/tmp/world"),"a"*32)=={g.WORLD+"/level.dat":b"synthetic"})
 if orchestr is not None:
  host=dict(raw_members)
  child="fr/tlc/playlab/ResetWindow$Result.class"
  host[child]=cls
  build=orchestr["archive_host_jar"]
  ok("exact real compiler member set",lambda:set(zipfile.ZipFile(io.BytesIO(build(host))).namelist())==set(host))
  ok("deterministic host nested archive",lambda:build(host)==build(dict(reversed(list(host.items())))))
  no("generic outer/archive policy still refuses nested grammar",lambda:g.archive_bytes(host))
  no("missing exact nested result class",lambda:build(raw_members))
  for extra in ("fr/tlc/playlab/ResetWindow$Unexpected.class","fr/tlc/playlab/RailStationPlayerHost$1.class",
                "fr/tlc/playlab/RESETWINDOW$RESULT.class","../ResetWindow$Result.class"):
   no("unexpected compiler member",lambda extra=extra:build({**host,extra:cls}))
  no("invalid nested class bytes",lambda:build({**host,child:b"not a class"}))
  no("oversized nested class bytes",lambda:build({**host,child:bytes((1<<20)+1)}))
 # Same quantitative marker trace as the actual 51315068753 output, anonymous UUIDs.
 trace=[l.replace("signal=0 rail=0 actor=0","signal=1 rail=1 actor=0").replace("19.00000 terminal_x=220.50000","18.52100 terminal_x=220.02100").replace("ticks=65","ticks=81") for l in marks]
 ok("actual marker trace shape (redacted, not complete native log)",lambda:g.parse_proof(raw(trace),0)==A)
 print(f"Rail318 synthetic parser/path/ZIP policy cases={len(cases)} PASS; no filesystem, native or player")
 return cases
if __name__=="__main__":
 from pathlib import Path
 import rail_release_gate as gate
 import rail_release_orchestrator as orchestrator
 here=Path(__file__).resolve().parent
 exercise(gate,(here.parent/"rail-player-host/neoforge.mods.toml").read_bytes(),vars(orchestrator))
