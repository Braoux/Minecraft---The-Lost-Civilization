#!/usr/bin/env python3
"""Synthetic loopback stand-in for Java socket, no game or protocol."""
import os
import select
import signal
import socket
import time

def main():
    if os.getuid()!=10000 or os.getgid()!=10000:return 2
    listener=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
    clients=set();stopping=False
    def stop(*_):
        nonlocal stopping
        stopping=True
    signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
    try:
        listener.bind(('127.0.0.1',25565));listener.listen(16);listener.setblocking(False)
        deadline=time.monotonic()+180
        print('TLC_ECHO_READY',flush=True)
        while not stopping and time.monotonic()<deadline:
            ready,_,_=select.select([listener,*clients],[],[],.1)
            for s in ready:
                if s is listener:
                    c,peer=listener.accept()
                    if peer[0]!='127.0.0.1' or len(clients)>=16:c.close()
                    else:c.settimeout(1);clients.add(c)
                else:
                    try:
                        raw=s.recv(65536)
                        if raw:s.sendall(raw);continue
                    except OSError:pass
                    clients.remove(s);s.close()
        if not stopping:return 2
        print('TLC_ECHO_STOPPED',flush=True);return 0
    except Exception:
        print('TLC_ECHO_REFUSED',flush=True);return 2
    finally:
        listener.close()
        for c in clients:c.close()

if __name__=='__main__':raise SystemExit(main())
