#!/usr/bin/env python3
"""Candidate narrowly bound TCP transport. No protocol parsing, credentials or logs."""
import fcntl
import ipaddress
import os
import select
import signal
import socket
import struct
import sys
import threading
import time

JAVA=('127.0.0.1',25565)
RELAY_PORT=25566
MAX_CONNECTIONS=8
BACKLOG=8
BUFFER=65536
IDLE_SECONDS=120
SESSION_SECONDS=12*3600
LEASE_SECONDS=12
PRIVATE=tuple(ipaddress.IPv4Network(x) for x in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16'))

def need(test):
    if not test:raise ValueError('transport refused')

def private_ip(value):
    ip=ipaddress.IPv4Address(value)
    need(str(ip)==value and any(ip in n for n in PRIVATE))
    return str(ip)

def interface_ip(name):
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
        raw=fcntl.ioctl(s.fileno(),0x8915,struct.pack('256s',name.encode('ascii')))
    return socket.inet_ntoa(raw[20:24])

def assert_namespace(expected,gateway):
    need(os.getuid()!=0 and private_ip(expected)!=private_ip(gateway))
    need({name for _,name in socket.if_nameindex()}=={'lo','eth0'})
    need(interface_ip('lo')=='127.0.0.1' and interface_ip('eth0')==expected)
    with open('/proc/net/route',encoding='ascii') as f:raw=f.read(4097)
    need(len(raw)<=4096)
    rows=[line.split() for line in raw.splitlines()[1:] if line.strip()]
    default=[row for row in rows if len(row)>=8 and row[1]=='00000000' and row[7]=='00000000']
    need(len(default)==1 and default[0][0]=='eth0' and int(default[0][3],16)&3==3)
    need(socket.inet_ntoa(struct.pack('<I',int(default[0][2],16)))==gateway)

def assert_java_listener():
    """Verify kernel listener for Java port, not merely its server.properties."""
    listeners=[]
    for name in ('/proc/net/tcp','/proc/net/tcp6'):
        with open(name,encoding='ascii') as f:raw=f.read((1<<20)+1)
        need(len(raw)<=1<<20)
        for line in raw.splitlines()[1:]:
            parts=line.split()
            need(len(parts)>=4)
            if parts[3]=='0A' and parts[1].split(':')[-1]==f'{JAVA[1]:04X}':
                listeners.append((name,parts[1]))
    need(listeners==[('/proc/net/tcp','0100007F:'+f'{JAVA[1]:04X}')])

def close_socket(sock):
    try:sock.shutdown(socket.SHUT_RDWR)
    except OSError:pass
    try:sock.close()
    except OSError:pass

class Relay:
    """Pure transport mechanism. Production main fixes endpoint and validates namespace.
    Test harness uses loopback-only sockets and ephemeral ports; no CLI bypass."""
    def __init__(self,address,upstream,allowed_peer,max_connections=MAX_CONNECTIONS):
        self.upstream=upstream;self.allowed_peer=allowed_peer;self.max_connections=max_connections
        self.stop_event=threading.Event();self.lock=threading.Lock()
        self.sockets=set();self.workers=set()
        self.listener=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
        try:
            self.listener.bind(address)
            need(self.listener.getsockname()[0]==address[0])
            self.listener.listen(BACKLOG);self.listener.setblocking(False)
        except BaseException:
            self.listener.close();raise
    def accept_one(self):
        try:client,peer=self.listener.accept()
        except BlockingIOError:return
        # The approved local host proxy must originate from the dedicated bridge
        # gateway. No direct LAN/container peer source is accepted or logged.
        if peer[0]!=self.allowed_peer or self.stop_event.is_set():
            close_socket(client);return
        with self.lock:
            if len(self.workers)>=self.max_connections:
                close_socket(client);return
            worker=threading.Thread(target=self._pump,args=(client,),daemon=True)
            self.sockets.add(client);self.workers.add(worker)
        try:worker.start()
        except RuntimeError:
            with self.lock:self.workers.discard(worker);self.sockets.discard(client)
            close_socket(client)
    def _pump(self,client):
        upstream=None
        try:
            if self.stop_event.is_set():return
            upstream=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
            upstream.settimeout(2)
            with self.lock:
                if self.stop_event.is_set():return
                self.sockets.add(upstream)
            upstream.connect(self.upstream)
            client.settimeout(2)
            pair={client:upstream,upstream:client};readable=set(pair)
            last=time.monotonic();start=last
            while readable and not self.stop_event.is_set():
                now=time.monotonic()
                if now-last>IDLE_SECONDS or now-start>SESSION_SECONDS:break
                ready,_,_=select.select(list(readable),[],[],.25)
                for src in ready:
                    raw=src.recv(BUFFER);dst=pair[src]
                    if not raw:
                        readable.remove(src)
                        try:dst.shutdown(socket.SHUT_WR)
                        except OSError:pass
                    else:
                        dst.sendall(raw);last=time.monotonic()
        except Exception:pass
        finally:
            close_socket(client)
            if upstream is not None:close_socket(upstream)
            with self.lock:
                self.sockets.discard(client)
                if upstream is not None:self.sockets.discard(upstream)
                self.workers.discard(threading.current_thread())
    def stop(self):
        self.stop_event.set();close_socket(self.listener)
        with self.lock:active=list(self.sockets);workers=list(self.workers)
        for sock in active:close_socket(sock)
        end=time.monotonic()+3
        for worker in workers:
            worker.join(max(0,end-time.monotonic()))

class Lease:
    """Host grants short renewals over private docker exec stdin only; EOF fails closed."""
    def __init__(self,fd):
        self.fd=fd;self.deadline=time.monotonic()+LEASE_SECONDS;self.granted=False
        self.pending=b'';self.stopped=False
    def poll(self):
        if self.stopped:return
        need(time.monotonic()<=self.deadline)
        if not select.select([self.fd],[],[],0)[0]:return
        data=os.read(self.fd,128)
        need(data)
        self.pending+=data
        need(len(self.pending)<=128)
        while b'\n' in self.pending:
            token,self.pending=self.pending.split(b'\n',1)
            # PowerShell can write CRLF. Exact commands only.
            if token in (b'TLC_STOP',b'TLC_STOP\r'):
                self.stopped=True;return
            need(token in (b'TLC_RENEW',b'TLC_RENEW\r'))
            self.granted=True;self.deadline=time.monotonic()+LEASE_SECONDS

def main():
    if len(sys.argv)!=5 or sys.argv[1]!='--expected-ip' or sys.argv[3]!='--gateway':
        print('TLC_TRANSPORT_REFUSED',flush=True);return 2
    expected,gateway=sys.argv[2],sys.argv[4]
    relay=None;stop=threading.Event()
    def halt(*_):stop.set()
    signal.signal(signal.SIGTERM,halt);signal.signal(signal.SIGINT,halt)
    try:
        # Exact expected IP/gateway must come from owned Docker inspect, not client.
        assert_namespace(expected,gateway)
        lease=Lease(0)
        while not lease.granted and not lease.stopped and not stop.is_set():
            lease.poll();time.sleep(.05)
        if lease.stopped or stop.is_set():return 0
        assert_namespace(expected,gateway);assert_java_listener()
        relay=Relay((expected,RELAY_PORT),JAVA,gateway)
        print('TLC_TRANSPORT_READY',flush=True)
        last=0
        while not lease.stopped and not stop.is_set():
            lease.poll()
            now=time.monotonic()
            if now-last>=1:
                assert_namespace(expected,gateway);assert_java_listener();last=now
            if lease.stopped or stop.is_set():break
            if select.select([relay.listener],[],[],.1)[0]:
                assert_namespace(expected,gateway);assert_java_listener();relay.accept_one()
        print('TLC_TRANSPORT_STOPPED',flush=True);return 0
    except Exception:
        print('TLC_TRANSPORT_REFUSED',flush=True);return 2
    finally:
        if relay is not None:relay.stop()

if __name__=='__main__':raise SystemExit(main())
