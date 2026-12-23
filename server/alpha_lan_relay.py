"""Non-listening relay prototype for a future, explicitly started private alpha LAN.

This module does NOT open a listener or discover/modify Windows networking.
Its caller must obtain and verify real OS/Docker evidence independently; a
constructed Snapshot is not proof of authority. No public activation path.
"""
from dataclasses import dataclass
import ipaddress
import re
import selectors
import socket
import threading
import time

BACKEND = ("127.0.0.1", 25578)
LAN_PORT = 25579
MAX_CONNECTIONS = 8
MAX_PER_PEER = 3
MIN_PEER_INTERVAL = 0.1
MAX_EVIDENCE_AGE = 5.0
IDLE_SECONDS = 120.0
SESSION_SECONDS = 12 * 60 * 60
BUFFER_LIMIT = 65536
PRIVATE = tuple(ipaddress.IPv4Network(v) for v in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16"))


class Refused(ValueError):
    pass


def need(ok, reason):
    if not ok:
        raise Refused(reason)


def private_ip(value):
    need(type(value) is str, "IPv4 required")
    address = ipaddress.IPv4Address(value)
    need(str(address) == value and any(address in n for n in PRIVATE), "RFC1918 IPv4 required")
    return address


@dataclass(frozen=True)
class Snapshot:
    """Trusted adapter's exact observation, not an authorization by itself."""
    interface_index: int
    host: str
    prefix: int
    gateway: str
    peers: tuple
    container_id: str
    release_id: str
    # Change of roster or other verified runtime identity invalidates the session.
    access_revision: str
    profile: str
    physical_active: bool
    route_exclusive: bool
    firewall_enabled: bool
    exact_loopback: bool
    authenticated_whitelist: bool

    def validate(self):
        need(type(self.interface_index) is int and self.interface_index > 0, "interface")
        need(self.profile == "Private" and all(v is True for v in (
            self.physical_active, self.route_exclusive, self.firewall_enabled,
            self.exact_loopback, self.authenticated_whitelist)), "context not verified")
        need(type(self.prefix) is int and 8 <= self.prefix <= 30, "prefix")
        host, gateway = private_ip(self.host), private_ip(self.gateway)
        net = ipaddress.IPv4Network((host, self.prefix), strict=False)
        need(any(net.subnet_of(n) for n in PRIVATE), "subnet outside RFC1918")
        reserved = {net.network_address, net.broadcast_address}
        need(gateway in net and gateway != host and host not in reserved and gateway not in reserved, "gateway")
        need(type(self.peers) is tuple and 1 <= len(self.peers) <= 3, "peer count")
        peers = tuple(private_ip(p) for p in self.peers)
        need(tuple(sorted(self.peers)) == self.peers and len(set(peers)) == len(peers)
             and all(p in net and p not in reserved|{host,gateway} for p in peers), "peer list")
        for value in (self.container_id,self.release_id,self.access_revision):
            need(type(value) is str and re.fullmatch(r"[a-f0-9]{64}",value), "identity")
        return self


class Gate:
    """One-use permit, tied to immutable verified snapshot and monotonic freshness."""
    def __init__(self, snapshot, clock=time.monotonic):
        self.snapshot = snapshot.validate()
        self.clock = clock
        self.lock = threading.Lock()
        self.stopped = threading.Event()
        self.last = clock()
        self.counts = {}
        self.last_connection = {}

    def _active(self):
        delta = self.clock() - self.last
        if not 0 <= delta <= MAX_EVIDENCE_AGE:
            self.stopped.set()
        return not self.stopped.is_set()

    def active(self):
        with self.lock:
            return self._active()

    def confirm(self, current):
        # A stopped/stale gate cannot be re-armed. Start a newly reviewed gate instead.
        with self.lock:
            try:
                same = current.validate() == self.snapshot
            except (ValueError,TypeError,AttributeError):
                same = False
            if not self._active() or not same:
                self.stopped.set()
                return False
            self.last = self.clock()
            return True

    def stop(self):
        with self.lock:
            self.stopped.set()

    def reserve(self, peer):
        with self.lock:
            if not self._active() or peer not in self.snapshot.peers:
                return False
            now = self.clock()
            if (self.counts.get(peer,0) >= MAX_PER_PEER
                    or sum(self.counts.values()) >= MAX_CONNECTIONS
                    or now-self.last_connection.get(peer,float("-inf")) < MIN_PEER_INTERVAL):
                return False
            self.last_connection[peer]=now
            self.counts[peer]=self.counts.get(peer,0)+1
            return True

    def release(self,peer):
        with self.lock:
            if self.counts.get(peer,0)>1:
                self.counts[peer]-=1
            else:
                self.counts.pop(peer,None)


def close_socket(sock):
    try:
        sock.close()
    except OSError:
        pass


def relay_pair(a,b,active,*,idle=IDLE_SECONDS,limit=SESSION_SECONDS,clock=time.monotonic):
    """Bounded full-duplex forwarding between already opened sockets.

    Both sockets are owned by this invocation and always closed. EOF propagates
    as half-close after draining data; cancellation is bounded by select timeout.
    """
    socks=(a,b)
    pending=[bytearray(),bytearray()]  # per destination
    eof=[False,False]
    shut=[False,False]
    start=last=clock()
    try:
        for s in socks:
            s.setblocking(False)
        with selectors.DefaultSelector() as selector:
            while active():
                now=clock()
                if now-start>=limit or now-last>=idle:
                    return "timeout"
                if all(eof) and not any(pending):
                    return "eof"
                for i,s in enumerate(socks):
                    if eof[1-i] and not pending[i] and not shut[i]:
                        s.shutdown(socket.SHUT_WR)
                        shut[i]=True
                    events=(selectors.EVENT_READ if not eof[i] and len(pending[1-i])<BUFFER_LIMIT else 0)
                    events|=(selectors.EVENT_WRITE if pending[i] else 0)
                    try:
                        selector.get_key(s)
                    except KeyError:
                        if events:selector.register(s,events,i)
                    else:
                        if events:selector.modify(s,events,i)
                        else:selector.unregister(s)
                if not selector.get_map():
                    return "eof"
                for key,events in selector.select(timeout=0.25):
                    if not active():return "invalidated"
                    i=key.data;s=key.fileobj
                    if events&selectors.EVENT_READ:
                        try:
                            data=s.recv(min(16384,BUFFER_LIMIT-len(pending[1-i])))
                        except BlockingIOError:
                            data=None
                        if data==b"":
                            eof[i]=True
                        elif data:
                            pending[1-i].extend(data)
                            last=clock()
                    if events&selectors.EVENT_WRITE and pending[i]:
                        try:n=s.send(pending[i])
                        except BlockingIOError:n=None
                        if n is not None:
                            if n<=0:return "io-error"
                            del pending[i][:n]
                            last=clock()
            return "invalidated"
    except (OSError,ValueError):
        return "io-error"
    finally:
        for s in socks:close_socket(s)


def handle_accepted(inbound,gate,verify_now):
    """Handle a socket accepted by a future supervised listener.

    The caller must pass a synchronous independent re-verifier that returns a
    fresh trusted Snapshot. This function never listens. The fixed loopback
    backend is only opened after source-IP reservation and exact re-verification.
    """
    peer=None;reserved=False;backend=None
    try:
        if inbound.family!=socket.AF_INET:
            return "peer-refused"
        address=inbound.getpeername()
        if not isinstance(address,tuple) or len(address)!=2:
            return "peer-refused"
        peer=address[0]
        if not gate.reserve(peer):
            return "peer-refused"
        reserved=True
        try:
            current=verify_now()
            if not gate.confirm(current):
                return "invalidated"
        except Exception:
            gate.stop()
            return "invalidated"
        if not gate.active():
            return "invalidated"
        backend=socket.create_connection(BACKEND,timeout=2.0)
        # Re-check after connect too, before forwarding even a single byte.
        # This reduces, but cannot eliminate, a race with external Docker changes.
        try:
            if not gate.confirm(verify_now()):
                return "invalidated"
        except Exception:
            gate.stop()
            return "invalidated"
        # relay_pair also checks freshness during every select cycle.
        return relay_pair(inbound,backend,gate.active)
    except OSError:
        return "io-error"
    finally:
        close_socket(inbound)
        if backend is not None:close_socket(backend)
        if reserved:gate.release(peer)
