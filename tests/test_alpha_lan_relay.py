"""Non-listening relay tests: synthetic facts and connected local socketpairs only."""
from dataclasses import replace
from pathlib import Path
import socket
import sys
import threading
import time
import unittest
from unittest.mock import Mock,patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"server"))
import alpha_lan_relay as r


def snapshot():
    return r.Snapshot(3,"192.168.10.20",24,"192.168.10.1",
                      ("192.168.10.21","192.168.10.22","192.168.10.23"),
                      "a"*64,"b"*64,"c"*64,"Private",True,True,True,True,True)


class Clock:
    def __init__(self):self.now=100.0
    def __call__(self):return self.now
    def advance(self,seconds):self.now+=seconds


class PolicyTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(snapshot().validate(),snapshot())
    def test_public_host(self):
        with self.assertRaises(ValueError):replace(snapshot(),host="8.8.8.8").validate()
    def test_loopback_wildcard_ipv6_rejected(self):
        for value in ("127.0.0.1","0.0.0.0","::1","169.254.1.1","100.64.1.1"):
            with self.subTest(value=value),self.assertRaises(ValueError):
                replace(snapshot(),host=value).validate()
    def test_wrong_profile_or_unverified(self):
        for changes in ({"profile":"Public"},{"physical_active":False},{"route_exclusive":False},
                        {"firewall_enabled":False},{"exact_loopback":False},{"authenticated_whitelist":False}):
            with self.subTest(changes=changes),self.assertRaises(ValueError):replace(snapshot(),**changes).validate()
    def test_bad_peers(self):
        for peers in ((),("192.168.10.1",),("192.168.10.20",),("192.168.10.255",),("192.168.10.0",),
                      ("192.168.11.21",),("192.168.10.21","192.168.10.21"),("192.168.10.22","192.168.10.21"),
                      snapshot().peers+("192.168.10.24",),("10.1.1.1",)):
            with self.subTest(peers=peers),self.assertRaises(ValueError):replace(snapshot(),peers=peers).validate()
    def test_prefix_reserved_gateway(self):
        for changes in ({"prefix":0},{"prefix":31},{"prefix":16,"host":"172.16.0.1","gateway":"192.168.10.1"},
                        {"gateway":"192.168.10.0"},{"host":"192.168.10.255"},{"gateway":"192.168.10.20"}):
            with self.subTest(changes=changes),self.assertRaises(ValueError):replace(snapshot(),**changes).validate()
    def test_identity_change_permanently_closes_gate(self):
        for changes in ({"container_id":"d"*64},{"release_id":"d"*64},{"access_revision":"d"*64},
                        {"interface_index":4},{"profile":"Public"},{"peers":("192.168.10.21",)}):
            gate=r.Gate(snapshot(),Clock())
            self.assertFalse(gate.confirm(replace(snapshot(),**changes)))
            self.assertFalse(gate.active())
            self.assertFalse(gate.confirm(snapshot()))
    def test_gate_staleness(self):
        c=Clock();gate=r.Gate(snapshot(),c)
        c.advance(4);self.assertTrue(gate.confirm(snapshot()))
        c.advance(6);self.assertFalse(gate.active())
        self.assertFalse(gate.confirm(snapshot()))
    def test_clock_backwards_refused(self):
        c=Clock();gate=r.Gate(snapshot(),c);c.advance(-1)
        self.assertFalse(gate.active())
    def test_budget_and_peer_rate(self):
        c=Clock();gate=r.Gate(snapshot(),c);p,q,v=snapshot().peers
        self.assertFalse(gate.reserve("192.168.10.24"))
        self.assertTrue(gate.reserve(p));self.assertFalse(gate.reserve(p))
        c.advance(1);self.assertTrue(gate.reserve(p));c.advance(1);self.assertTrue(gate.reserve(p))
        c.advance(1);self.assertFalse(gate.reserve(p))
        for peer in (q,v):
            for _ in range(3 if peer==q else 2):
                c.advance(.2);self.assertTrue(gate.reserve(peer))
        c.advance(.2);self.assertFalse(gate.reserve(v))
        gate.release(p);self.assertTrue(gate.reserve(v))
        gate.stop();self.assertFalse(gate.reserve(p))


class AcceptedTests(unittest.TestCase):
    def fake(self,peer,family=socket.AF_INET):
        s=Mock();s.family=family;s.getpeername.return_value=(peer,12345)
        return s
    def test_unauthorized_never_connects(self):
        for peer,family in (("192.168.10.24",socket.AF_INET),("192.168.10.21",socket.AF_INET6)):
            s=self.fake(peer,family);gate=r.Gate(snapshot())
            with patch.object(r.socket,"create_connection") as connect:
                check=Mock(return_value=snapshot())
                self.assertEqual(r.handle_accepted(s,gate,check),"peer-refused")
                check.assert_not_called();connect.assert_not_called();s.close.assert_called()
    def test_reverify_failure_no_backend(self):
        for check in (Mock(side_effect=RuntimeError()),Mock(return_value=replace(snapshot(),container_id="d"*64))):
            gate=r.Gate(snapshot());s=self.fake(snapshot().peers[0])
            with patch.object(r.socket,"create_connection") as connect:
                self.assertEqual(r.handle_accepted(s,gate,check),"invalidated")
                connect.assert_not_called();self.assertFalse(gate.active());self.assertEqual(gate.counts,{})
    def test_fixed_backend_and_release(self):
        gate=r.Gate(snapshot());s=self.fake(snapshot().peers[0]);backend=Mock()
        with patch.object(r.socket,"create_connection",return_value=backend) as connect,patch.object(r,"relay_pair",return_value="eof") as forward:
            self.assertEqual(r.handle_accepted(s,gate,lambda:snapshot()),"eof")
            connect.assert_called_once_with(("127.0.0.1",25578),timeout=2.0)
            forward.assert_called_once();self.assertEqual(gate.counts,{})
            backend.close.assert_called()
    def test_backend_change_during_connect(self):
        gate=r.Gate(snapshot());s=self.fake(snapshot().peers[0]);backend=Mock()
        def connect(*_a,**_k):gate.stop();return backend
        with patch.object(r.socket,"create_connection",side_effect=connect),patch.object(r,"relay_pair") as f:
            self.assertEqual(r.handle_accepted(s,gate,lambda:snapshot()),"invalidated")
            f.assert_not_called();self.assertEqual(gate.counts,{})
    def test_postconnect_mismatch_no_forward(self):
        gate=r.Gate(snapshot());s=self.fake(snapshot().peers[0]);backend=Mock()
        check=Mock(side_effect=[snapshot(),replace(snapshot(),container_id="d"*64)])
        with patch.object(r.socket,"create_connection",return_value=backend),patch.object(r,"relay_pair") as f:
            self.assertEqual(r.handle_accepted(s,gate,check),"invalidated")
            f.assert_not_called();backend.close.assert_called();self.assertEqual(gate.counts,{})
    def test_connect_failure_releases(self):
        gate=r.Gate(snapshot());s=self.fake(snapshot().peers[0])
        with patch.object(r.socket,"create_connection",side_effect=OSError):
            self.assertEqual(r.handle_accepted(s,gate,lambda:snapshot()),"io-error")
            self.assertEqual(gate.counts,{});s.close.assert_called()


def recv_exact(sock,length):
    data=bytearray()
    while len(data)<length:
        chunk=sock.recv(length-len(data))
        if not chunk:raise RuntimeError("unexpected EOF")
        data.extend(chunk)
    return bytes(data)


class SocketPairTests(unittest.TestCase):
    def setUp(self):
        self.a,self.pa=socket.socketpair();self.b,self.pb=socket.socketpair()
        self.a.settimeout(3);self.b.settimeout(3)
        self.live=threading.Event();self.live.set()
        self.t=None;self.result=[]
    def tearDown(self):
        self.live.clear()
        for s in (self.a,self.pa,self.b,self.pb):
            try:s.close()
            except OSError:pass
        if self.t:self.t.join(3);self.assertFalse(self.t.is_alive())
    def launch(self,**kwargs):
        self.t=threading.Thread(target=lambda:self.result.append(r.relay_pair(self.pa,self.pb,self.live.is_set,**kwargs)),daemon=True)
        self.t.start()
    def test_full_duplex_half_close(self):
        self.launch()
        self.a.sendall(b"hello");self.assertEqual(recv_exact(self.b,5),b"hello")
        self.b.sendall(b"reply");self.assertEqual(recv_exact(self.a,5),b"reply")
        self.a.shutdown(socket.SHUT_WR);self.assertEqual(self.b.recv(1),b"")
        self.b.sendall(b"after");self.assertEqual(recv_exact(self.a,5),b"after")
        self.b.shutdown(socket.SHUT_WR);self.assertEqual(self.a.recv(1),b"")
        self.t.join(3);self.assertEqual(self.result,["eof"])
    def test_large_data_and_backpressure(self):
        self.launch()
        payload=bytes(range(256))*4096
        sender=threading.Thread(target=lambda:self.a.sendall(payload),daemon=True);sender.start()
        time.sleep(.03)
        chunks=bytearray()
        while len(chunks)<len(payload):
            data=self.b.recv(10000);self.assertTrue(data);chunks.extend(data)
        sender.join(3);self.assertFalse(sender.is_alive());self.assertEqual(chunks,payload)
        self.live.clear();self.t.join(3);self.assertEqual(self.result,["invalidated"])
    def test_invalidation_closes_active_connections(self):
        self.launch()
        self.a.sendall(b"x");self.assertEqual(self.b.recv(1),b"x")
        self.live.clear();self.t.join(3)
        self.assertEqual(self.result,["invalidated"])
        self.assertEqual(self.a.recv(1),b"");self.assertEqual(self.b.recv(1),b"")
    def test_idle_limit(self):
        self.launch(idle=.1)
        self.t.join(3);self.assertEqual(self.result,["timeout"])


if __name__=="__main__":unittest.main()
