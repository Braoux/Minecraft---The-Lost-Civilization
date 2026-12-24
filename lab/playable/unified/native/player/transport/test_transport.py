"""Loopback-only real socket and lease tests, static Windows topology guard review."""
import os
import socket
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch
import relay

HERE=Path(__file__).resolve().parent

class LocalRelay(unittest.TestCase):
    def setUp(self):
        self.echo=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
        self.echo.bind(('127.0.0.1',0));self.echo.listen(8);self.echo.settimeout(.1)
        self.end=threading.Event();self.connections=[];self.threads=[]
        self.thread=threading.Thread(target=self.echo_loop,daemon=True);self.thread.start()
        self.bridge=relay.Relay(('127.0.0.2',0),self.echo.getsockname(),'127.0.0.1',max_connections=2)
        self.address=self.bridge.listener.getsockname()
        self.relay_thread=threading.Thread(target=self.relay_loop,daemon=True);self.relay_thread.start()
    def echo_loop(self):
        def echo(c):
            try:
                c.settimeout(.1)
                while not self.end.is_set():
                    try:raw=c.recv(65536)
                    except TimeoutError:continue
                    if not raw:
                        c.shutdown(socket.SHUT_WR);break
                    c.sendall(raw)
            except OSError:pass
            finally:c.close()
        while not self.end.is_set():
            try:c,_=self.echo.accept()
            except TimeoutError:continue
            except OSError:return
            self.connections.append(c)
            t=threading.Thread(target=echo,args=(c,),daemon=True);self.threads.append(t);t.start()
    def relay_loop(self):
        import select
        try:
            while not self.end.is_set() and not self.bridge.stop_event.is_set():
                if select.select([self.bridge.listener],[],[],.05)[0]:self.bridge.accept_one()
        except (OSError,ValueError):pass
    def connect(self,source='127.0.0.1'):
        return socket.create_connection(self.address,timeout=2,source_address=(source,0))
    def wait_workers(self,count):
        finish=time.monotonic()+2
        while time.monotonic()<finish:
            with self.bridge.lock:
                if len(self.bridge.workers)==count:return
            time.sleep(.01)
        self.fail('unexpected worker count')
    def assert_closed(self,client):
        try: self.assertEqual(client.recv(1),b'')
        except (ConnectionResetError,BrokenPipeError):pass
    def tearDown(self):
        self.end.set();self.bridge.stop();self.echo.close()
        for c in self.connections:relay.close_socket(c)
        self.thread.join(1);self.relay_thread.join(1)
        for t in self.threads:t.join(1)
    def test_exact_bind_bidirectional_halfclose(self):
        self.assertEqual(self.address[0],'127.0.0.2')
        with self.assertRaises((ConnectionRefusedError,TimeoutError)):
            with socket.create_connection(('127.0.0.1',self.address[1]),timeout=.5):pass
        with self.connect() as c:
            payload=b'synthetic-test-frame\x00\xff'*10000
            # Interleaved to avoid synthetic echo deadlock on socket send window.
            sent=0;received=bytearray()
            while sent<len(payload):
                part=payload[sent:sent+32768];c.sendall(part);sent+=len(part)
                while len(received)<sent:received.extend(c.recv(65536))
            c.shutdown(socket.SHUT_WR);self.assertEqual(c.recv(1),b'')
            self.assertEqual(bytes(received),payload)
        self.wait_workers(0)
    def test_wrong_peer_and_capacity_and_stop(self):
        with self.connect('127.0.0.3') as wrong:self.assert_closed(wrong)
        self.wait_workers(0)
        with self.connect() as first,self.connect() as second:
            self.wait_workers(2)
            with self.connect() as third:self.assert_closed(third)
            self.wait_workers(2)
            first.sendall(b'x');self.assertEqual(first.recv(1),b'x')
            self.bridge.stop()
            self.assert_closed(first);self.assert_closed(second)
        self.wait_workers(0)

class GateAndLease(unittest.TestCase):
    def test_private_addresses_and_default_route(self):
        for bad in ('127.0.0.1','0.0.0.0','::1','8.8.8.8','172.32.0.1','192.168.001.2','169.254.1.1'):
            with self.assertRaises(ValueError):relay.private_ip(bad)
        self.assertEqual(relay.private_ip('172.21.1.2'),'172.21.1.2')
        import io
        route='Iface Destination Gateway Flags RefCnt Use Metric Mask MTU Window IRTT\neth0 00000000 010115AC 0003 0 0 0 00000000 0 0 0\n'
        with patch.object(relay.os,'getuid',return_value=10000),patch.object(relay.socket,'if_nameindex',return_value=[(1,'lo'),(2,'eth0')]),patch.object(relay,'interface_ip',side_effect=['127.0.0.1','172.21.1.2']),patch('builtins.open',return_value=io.StringIO(route)):
            relay.assert_namespace('172.21.1.2','172.21.1.1')
        with patch.object(relay.os,'getuid',return_value=10000),patch.object(relay.socket,'if_nameindex',return_value=[(1,'lo'),(2,'eth0'),(3,'eth1')]):
            with self.assertRaises(ValueError):relay.assert_namespace('172.21.1.2','172.21.1.1')
        with patch.object(relay.os,'getuid',return_value=0):
            with self.assertRaises(ValueError):relay.assert_namespace('172.21.1.2','172.21.1.1')
    def test_kernel_listener_shape_not_properties(self):
        import io
        header='local_address rem_address st\n'
        def text(address):return header+'0: '+address+' 00000000:0000 0A\n'
        with patch('builtins.open',side_effect=[io.StringIO(text('0100007F:63DD')),io.StringIO(header)]):
            relay.assert_java_listener()
        for bad in (text('00000000:63DD'),text('0200007F:63DD'),header):
            with patch('builtins.open',side_effect=[io.StringIO(bad),io.StringIO(header)]):
                with self.assertRaises(ValueError):relay.assert_java_listener()
        with patch('builtins.open',side_effect=[io.StringIO(text('0100007F:63DD')),io.StringIO(text('00000000000000000000000000000000:63DD'))]):
            with self.assertRaises(ValueError):relay.assert_java_listener()

    def test_lease_renew_stop_invalid_eof_expiry(self):
        r,w=os.pipe()
        try:
            lease=relay.Lease(r);self.assertFalse(lease.granted)
            os.write(w,b'TLC_RENEW\r\n');lease.poll();self.assertTrue(lease.granted)
            os.write(w,b'TLC_STOP\n');lease.poll();self.assertTrue(lease.stopped)
            fresh=relay.Lease(r);os.write(w,b'arbitrary\n')
            with self.assertRaises(ValueError):fresh.poll()
            fresh=relay.Lease(r);fresh.deadline=time.monotonic()-1
            with self.assertRaises(ValueError):fresh.poll()
            os.close(w);w=None
            with self.assertRaises(ValueError):relay.Lease(r).poll()
        finally:
            os.close(r)
            if w is not None:os.close(w)
    def test_fixed_production_contract(self):
        self.assertEqual(relay.JAVA,('127.0.0.1',25565));self.assertEqual(relay.RELAY_PORT,25566)
        s=(HERE/'relay.py').read_text();p=(HERE/'Transport.ps1').read_text()
        self.assertIn('Relay((expected,RELAY_PORT),JAVA,gateway)',s)
        for needle in ('DockerExe','dockerDesktopLinuxEngine','28.0.0','Get-NetTCPConnection',
                       '25566/tcp','127.0.0.1','NetworkID','EndpointID','enable_icc','gateway_mode_ipv4',
                       'Same-Keys $n.Containers','TLC_RENEW','TLC_STOP','CapDrop','SecurityOpt'):
            self.assertIn(needle,p)
        self.assertNotIn('docker.sock',p);self.assertNotIn("'0.0.0.0'",s)

if __name__=='__main__':unittest.main()
