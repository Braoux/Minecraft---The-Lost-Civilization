#!/usr/bin/env python3
"""Train290 launcher path contract. Pure candidate only; never invokes Docker.
The verified Windows launcher must consume this policy with real local engine,
exact archive, authenticated profile and same-path closed smoke evidence."""
import json,re,uuid
from dataclasses import dataclass
ARCHIVE_SHA="55da7dcd38f1ba719ab9073d0a7c01d8f4b92e7a9ce3d875cac944992e705413"
CLIENT_PACK_SHA="bb131536dd0024e3bed59836cab048b29adf9150ece062279c9b8d2209fb539e"
PROJECT="tlc-playlab-create-train-290-v1"
PORT=25580
WORLD_PREFIX="tlc-create-train290-"
# Neither this policy nor any environment variable authorizes a player start.
DOCKER_PATH_QUALIFIED=False
PLAYER_RELEASE=False
class Refused(ValueError):pass
def need(v):
 if not v:raise Refused("train trial policy refused")
def canonical_nonce(n):
 need(type(n) is str and re.fullmatch("[a-f0-9]{32}",n) is not None);return n
def confirmed_whitelist(profiles):
 # Caller obtains these only from official Mojang/Microsoft profile lookup
 # by requested exact pseudonyms; no generated offline identities, no passwords.
 need(type(profiles) in (list,tuple) and 1<=len(profiles)<=4)
 names=set();ids=set();out=[]
 for p in profiles:
  need(type(p) is dict and set(p)=={"name","id"} and type(p["name"]) is type(p["id"]) is str)
  name=p["name"];raw=p["id"]
  need(re.fullmatch("[A-Za-z0-9_]{3,16}",name) and re.fullmatch("[a-f0-9]{32}",raw))
  u=uuid.UUID(hex=raw);need(u.int!=0 and name.casefold() not in names and raw not in ids)
  names.add(name.casefold());ids.add(raw);out.append({"name":name,"uuid":str(u)})
 return (json.dumps(out,sort_keys=True,separators=(",",":"))+"\n").encode("ascii")
def properties(nonce,mode,profiles=()):
 nonce=canonical_nonce(nonce);need(mode in ("closed","player"))
 if mode=="closed":
  need(not profiles);whitelist=b"[]\n";network="none";publish=None
 else:
  whitelist=confirmed_whitelist(profiles);network="bridge";publish="127.0.0.1:"+str(PORT)+":25565"
 p={"level-name":WORLD_PREFIX+nonce,"level-seed":"2902026","level-type":"minecraft:flat","generate-structures":"false",
   "generator-settings":json.dumps({"biome":"minecraft:plains","layers":[{"block":"minecraft:bedrock","height":1},{"block":"minecraft:dirt","height":2},{"block":"minecraft:grass_block","height":1}],"structure_overrides":[]},separators=(",",":")),
   "server-ip":"127.0.0.1" if mode=="closed" else "0.0.0.0","server-port":"0" if mode=="closed" else "25565",
   "online-mode":"true","white-list":"true","enforce-whitelist":"true","enable-rcon":"false","enable-query":"false","enable-status":"false","enable-jmx-monitoring":"false",
   "max-players":"1" if mode=="closed" else "4","difficulty":"peaceful","gamemode":"adventure","force-gamemode":"true","spawn-animals":"false","spawn-monsters":"false","spawn-npcs":"false","spawn-protection":"0"}
 return {"world":WORLD_PREFIX+nonce,"volume":PROJECT+"-"+nonce,"network":network,"publish":publish,"properties":p,"whitelist":whitelist,"ops":b"[]\n"}
def stopped_reset_plan(old_nonce,new_nonce):
 # Adapter must independently establish exact local Docker engine/container
 # identity, clean stop and zero live processes, no player/passenger. This
 # policy does not inspect or destroy any existing object.
 old=canonical_nonce(old_nonce);new=canonical_nonce(new_nonce);need(old!=new)
 return {"source_archive_sha256":ARCHIVE_SHA,"preserve":PROJECT+"-"+old,"create":PROJECT+"-"+new,"delete_volume":False,"overwrite":False}
def player_start_manifest(_manifest):
 # Future release assembler may replace these literals only after actual
 # same-path closed Docker proof and independent exact release validation.
 need(DOCKER_PATH_QUALIFIED is True and PLAYER_RELEASE is True)
 raise Refused("player trial adapter not yet delivered")
