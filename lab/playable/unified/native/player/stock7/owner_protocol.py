"""Exact future schema7 local subprocess handshake, no subprocess/activation.
Requires new native four-body readback AND the existing ground/train hook
marker before accepting READY. Commands confined to whitelist add and stop.
"""
import re

WAIT=b'TLC_NATIVE_PLAYER_WAITING'
BODY=b'TLC_STOCK7_READBACK_WAITING bodies=4 crew_airship_parked=1 players=0 ready=0'
TRIAL=b'TLC_GROUND_TRAIN_TRIAL_FIXTURES_WAITING stations=2 landings=6 mixins=3 players=0 ready=0'
READY={b'TLC_NATIVE_PLAYER_READY stations=2':2,b'TLC_NATIVE_PLAYER_READY stations=1 rail_degraded=1':1}
OTHER={b'TLC_NATIVE_PLAYER_ESCAPE_UNRECORDED reason=journal_unavailable',b'TLC_NATIVE_PLAYER_ESCAPE_UNRECORDED reason=outside_schema'}
STOP=b'Stopping server'
SAVE=b'All dimensions are saved'
LOGGER=rb'\[[0-9]{2}:[0-9]{2}:[0-9]{2}\] \[Server thread/INFO\] \[minecraft/MinecraftServer\]: '
STOP_LINE=re.compile(LOGGER+rb'Stopping server')
SAVE_LINE=re.compile(LOGGER+rb'ThreadedAnvilChunkStorage: All dimensions are saved')
PREFIXES=(b'TLC_NATIVE_PLAYER_',b'TLC_STOCK7_READBACK_WAITING',b'TLC_GROUND_TRAIN_TRIAL_FIXTURES_WAITING')
ACTIVATION=False

def names_input(names):
    if type(names) not in (tuple,list) or not 1<=len(names)<=4 or any(type(n) is not str or re.fullmatch('[A-Za-z0-9_]{3,16}',n) is None for n in names) or len({n.lower() for n in names})!=len(names):
        raise ValueError('stock7 whitelist')
    return tuple(names)

def observe(line):
    return any(p in line for p in (*PREFIXES,STOP,SAVE,b'logged in with entity id',b'joined the game'))

class Protocol:
    def __init__(self,names,verify):
        self.names=names_input(names);self.verify=verify
        self.waited=False;self.whitelist_sent=False;self.body=False;self.trial=False
        self.ready=0;self.sent_stop=False;self.stopping=False;self.saved=False;self.fault=False;self.bridge_closed=False;self.stop_after_closed=False
    def observed_closed_transport(self):
        """Caller must first verify the owned listener/bridge actually closed."""
        self.bridge_closed=True
    def stop(self):
        if self.sent_stop:return []
        self.sent_stop=True;self.stop_after_closed=self.bridge_closed;return ['stop']
    def mark(self,line):
        commands=[];events=[]
        if type(line) is not bytes or len(line)>8192:self.fault=True;line=b''
        if b'logged in with entity id' in line or b'joined the game' in line:
            if not self.ready:self.fault=True
        if any(p in line for p in PREFIXES):
            row=line.rstrip(b'\r\n')
            if row==WAIT and not self.waited and not self.sent_stop and not self.fault:
                self.waited=True;self.whitelist_sent=True;commands=['whitelist add '+name for name in self.names]
            elif row==BODY and self.waited and not self.body and not self.ready and not self.sent_stop and not self.fault:
                self.body=True
            elif row==TRIAL and self.waited and self.body and not self.trial and not self.ready and not self.sent_stop and not self.fault:
                self.trial=True
            elif row in READY and self.waited and self.whitelist_sent and self.body and self.trial and not self.ready and not self.sent_stop and not self.fault:
                try:
                    if self.verify(self.names) is not True:raise ValueError('whitelist')
                    self.ready=READY[row];events.append(f'TLC_LOCAL_OWNER_READY stations={self.ready}')
                except Exception:self.fault=True
            elif row in OTHER and self.ready and not self.sent_stop:pass
            else:self.fault=True
        native=line.rstrip(b'\r\n')
        if STOP_LINE.fullmatch(native):
            if not self.sent_stop or self.stopping:self.fault=True
            self.stopping=True
        if SAVE_LINE.fullmatch(native) and self.stopping:
            if self.saved:self.fault=True
            self.saved=True
        if self.fault:commands=self.stop();events.append('TLC_LOCAL_OWNER_REFUSED')
        return commands,events
    def clean(self,code):return code==0 and self.sent_stop and self.stopping and self.saved and self.bridge_closed and self.stop_after_closed
    def success(self,code):return bool(self.ready and self.body and self.trial and self.clean(code) and not self.fault)
