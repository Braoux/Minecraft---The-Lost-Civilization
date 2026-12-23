"""Offline synthetic shape tests only; no real interface nor network activity."""
import unittest
from private_lan_model import plan,model_lan,Refused
def fixture():
    c=dict(adapter_id="SYNTHETIC_PHYSICAL",ipv4="192.168.10.2",prefix=24,peers=["192.168.10.3","192.168.10.4","192.168.10.5"],roster_count=4,explicit_optin=True,trusted_network_ack=True)
    o=dict(adapter_id=c["adapter_id"],ipv4=c["ipv4"],prefix=c["prefix"],profile="Private",adapter_kind="Ethernet",match_count=1,preferred=True,direct_subnet=True,no_forwarding_observed=True,policy_scope_confirmed=True,port_available=True,docker_desktop_engine28_plus=True,online_auth=True,whitelist_exact=True,ops_empty=True)
    return c,o
class Model(unittest.TestCase):
    def bad(self,c_change=None,o_change=None):
        c,o=fixture()
        if c_change:c_change(c)
        if o_change:o_change(o)
        with self.assertRaises(Refused):model_lan(c,o)
    def test_local(self):self.assertEqual(plan("local"),{"network":"bridge","ports":{"25565/tcp":[{"HostIp":"127.0.0.1","HostPort":"25584"}]}})
    def test_smoke(self):self.assertEqual(plan("smoke"),{"network":"none","ports":{}})
    def test_smoke_override(self):
        with self.assertRaises(Refused):plan("smoke",fixture()[0])
    def test_local_override(self):
        with self.assertRaises(Refused):plan("local",fixture()[0])
    def test_lan_locked(self):
        with self.assertRaises(Refused):plan("lan",*fixture())
    def test_shape_exact(self):
        self.assertEqual(model_lan(*fixture()),{"network":"bridge","ports":{"25565/tcp":[{"HostIp":"192.168.10.2","HostPort":"25584"}]}})
    def test_non_private_ips(self):
        for addr in ("0.0.0.0","127.0.0.1","8.8.8.8","169.254.1.1","100.64.5.2","::1","192.168.010.2","10.0.0.2:25584"):
            self.bad(lambda c:c.update(ipv4=addr))
    def test_no_optin(self):self.bad(lambda c:c.update(explicit_optin=False))
    def test_no_ack(self):self.bad(lambda c:c.update(trusted_network_ack=False))
    def test_public(self):self.bad(o_change=lambda o:o.update(profile="Public"))
    def test_virtual(self):self.bad(o_change=lambda o:o.update(adapter_kind="VPN"))
    def test_ambiguous(self):self.bad(o_change=lambda o:o.update(match_count=2))
    def test_stale_ip(self):self.bad(o_change=lambda o:o.update(ipv4="192.168.10.9"))
    def test_wrong_interface(self):self.bad(o_change=lambda o:o.update(adapter_id="OTHER"))
    def test_bad_prefix(self):self.bad(lambda c:c.update(prefix=0))
    def test_bad_peer(self):self.bad(lambda c:c.update(peers=["192.168.11.3"]))
    def test_self_peer(self):self.bad(lambda c:c.update(peers=["192.168.10.2"]))
    def test_broadcast_peer(self):self.bad(lambda c:c.update(peers=["192.168.10.255"]))
    def test_dup_peer(self):self.bad(lambda c:c.update(peers=["192.168.10.3","192.168.10.3"]))
    def test_roster(self):
        for count in (0,5,True):self.bad(lambda c:c.update(roster_count=count))
    def test_all_required_observations(self):
        for key in ("preferred","direct_subnet","no_forwarding_observed","policy_scope_confirmed","port_available","docker_desktop_engine28_plus","online_auth","whitelist_exact","ops_empty"):
            self.bad(o_change=lambda o:o.update({key:False}))
            self.bad(o_change=lambda o:o.pop(key))
    def test_no_config_injection(self):self.bad(lambda c:c.update(port=25565))
    def test_no_observation_injection(self):self.bad(o_change=lambda o:o.update(extra=True))
if __name__=="__main__":unittest.main()
