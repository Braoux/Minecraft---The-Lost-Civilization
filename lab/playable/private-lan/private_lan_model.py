"""Pure private-LAN design model; never opens ports or changes network settings.
This is not a Windows probe and cannot authenticate observed host policy.
A live launcher must independently derive all observations and pass actual proof.
"""
from ipaddress import IPv4Address, IPv4Network

RFC1918=tuple(IPv4Network(x) for x in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16"))
PORT=25584
LAN_PATH_QUALIFIED=False

class Refused(ValueError): pass
def need(test,reason):
    if not test:raise Refused(reason)
def exact_ipv4(value):
    need(type(value) is str,"IP")
    try:a=IPv4Address(value)
    except ValueError:raise Refused("IP")
    need(str(a)==value and any(a in n for n in RFC1918),"RFC1918")
    return a
def plan(mode,config=None,observation=None):
    """Pure proposed publish map. LAN stays disabled in all shipped source."""
    if mode=="smoke":
        need(config is None,"SMOKE_CONFIG")
        return {"network":"none","ports":{}}
    if mode=="local":
        need(config is None,"LOCAL_CONFIG")
        return {"network":"bridge","ports":{"25565/tcp":[{"HostIp":"127.0.0.1","HostPort":str(PORT)}]}}
    need(mode=="lan","MODE")
    need(LAN_PATH_QUALIFIED,"UNQUALIFIED")
    return model_lan(config,observation)
def model_lan(config,obs):
    """Pure shape for tests and review. Not a production admission gate."""
    try:
        need(type(config) is dict and type(obs) is dict,"TYPE")
        need(set(config)=={"adapter_id","ipv4","prefix","peers","roster_count","explicit_optin","trusted_network_ack"},"CONFIG_KEYS")
        need(config["explicit_optin"] is True and config["trusted_network_ack"] is True,"OPTIN")
        aid=config["adapter_id"]
        need(type(aid) is str and 0<len(aid)<=128,"ADAPTER")
        ip=exact_ipv4(config["ipv4"])
        pref=config["prefix"]
        need(type(pref) is int and 8<=pref<=30,"PREFIX")
        net=IPv4Network((ip,pref),strict=False)
        need(any(net.subnet_of(n) for n in RFC1918),"SUBNET")
        need(ip not in (net.network_address,net.broadcast_address),"ADDRESS")
        peers=config["peers"]; count=config["roster_count"]
        need(type(count) is int and 1<=count<=4 and type(peers) is list and 1<=len(peers)<=count,"ROSTER")
        peers=tuple(exact_ipv4(p) for p in peers)
        need(len(set(peers))==len(peers) and all(p in net and p not in (ip,net.network_address,net.broadcast_address) for p in peers),"PEERS")
        # Host policy facts must be derived by a separate native verifier; not
        # configuration-controlled. Booleans are placeholders in this pure model.
        need(set(obs)=={"adapter_id","ipv4","prefix","profile","adapter_kind","match_count","preferred","direct_subnet","no_forwarding_observed","policy_scope_confirmed","port_available","docker_desktop_engine28_plus","online_auth","whitelist_exact","ops_empty"},"OBS_KEYS")
        need(obs["adapter_id"]==aid and obs["ipv4"]==str(ip) and type(obs["prefix"]) is int and obs["prefix"]==pref,"STALE")
        need(obs["profile"]=="Private" and obs["adapter_kind"] in ("Ethernet","WiFi") and type(obs["match_count"]) is int and obs["match_count"]==1,"PRIVATE_PHYSICAL")
        need(all(obs[k] is True for k in ("preferred","direct_subnet","no_forwarding_observed","policy_scope_confirmed","port_available","docker_desktop_engine28_plus","online_auth","whitelist_exact","ops_empty")),"UNVERIFIED")
        return {"network":"bridge","ports":{"25565/tcp":[{"HostIp":str(ip),"HostPort":str(PORT)}]}}
    except (KeyError,TypeError,AttributeError):raise Refused("MISSING")
