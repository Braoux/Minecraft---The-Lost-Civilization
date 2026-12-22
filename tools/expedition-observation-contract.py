"""Generic observation contract for synthetic fixtures only. No campaign facts, real actor authentication, or game-world access."""
from dataclasses import dataclass
from enum import Enum
class Value(Enum): VALUE_A=0;VALUE_B=1;UNKNOWN=2
class Post(Enum): POST_A='a';POST_B='b'
@dataclass(frozen=True)
class Phase:
 trial:str
 # Monotonic server-local counter. A phase is only stable when witnessed by the adapter.
 revision:int
 stable:bool
@dataclass(frozen=True)
class Witness:
 phase:Phase
 post:Post
 value:Value
 actor:str
 local:bool
 eligible:bool
 voluntary:bool
 # Local block identity and observer visibility predicate certified by adapter, not self-report.
 exact:bool
@dataclass(frozen=True)
class Note:
 phase:Phase
 post:Post
 value:Value
 actor:str
class Ledger:
 MAX=64
 def __init__(self,trial):
  if not isinstance(trial,str)or not trial or len(trial)>64:raise ValueError('trial')
  self.trial=trial;self.pending={};self.notes={};self.shared=set();self.rev=-1;self.phase=None
 def set_phase(self,phase):
  if not isinstance(phase,Phase)or phase.trial!=self.trial or type(phase.revision)is not int or phase.revision<0 or type(phase.stable)is not bool:return False
  if phase.revision<self.rev:return False
  if phase.revision==self.rev and self.phase and self.phase.stable and not phase.stable:
   # Unknown invalidates uncommitted samples, preserving historic notes, not an OFF phase.
   self.pending.clear();self.phase=phase;return True
  if phase.revision==self.rev and self.phase!=phase:return False
  if phase.revision>self.rev:self.pending.clear();self.rev=phase.revision
  self.phase=phase;return True
 def capture(self,w):
  if not isinstance(w,Witness)or not isinstance(w.phase,Phase)or w.phase!=self.phase or not w.phase.stable or type(w.post)is not Post or type(w.value)is not Value or not isinstance(w.actor,str)or not w.actor or len(w.actor)>80 or any(v is not True for v in (w.local,w.eligible,w.voluntary,w.exact)):return False
  # Only an admissible local attempt may invalidate its own previous sample.
  if w.value is Value.UNKNOWN:
   self.pending.pop(w.actor,None)
   return False
  if w.actor not in self.pending and len(self.pending)>=self.MAX:return False
  self.pending[w.actor]=Note(w.phase,w.post,w.value,w.actor);return True
 def record(self,actor):
  if not isinstance(actor,str):return False
  n=self.pending.get(actor)
  if n is None or n.phase!=self.phase or not n.phase.stable:return False
  key=(actor,n.phase.revision,n.post)
  if key in self.notes:
   # Retry idempotent; inconsistent repeat cannot overwrite a signed local note.
   if self.notes[key]!=n:return False
  elif len(self.notes)>=self.MAX:return False
  else:self.notes[key]=n
  self.pending.pop(actor,None);return True
 def publish(self,actor,confirmed):
  if confirmed is not True or not isinstance(actor,str):return False
  keys={k for k in self.notes if k[0]==actor}
  if not keys:return False
  self.shared|=keys;return True
 def withdraw(self,actor):
  if not isinstance(actor,str):return False
  keys={k for k in self.shared if k[0]==actor};self.shared-=keys;return bool(keys)
 def forget(self,actor):
  if not isinstance(actor,str):return False
  changed=bool(self.pending.pop(actor,None));self.withdraw(actor)
  keys={k for k in self.notes if k[0]==actor};changed|=bool(keys)
  for k in keys:del self.notes[k]
  return changed
 def compare(self, pattern=None):
  # Only shared snapshots are compared; don't reveal actor tokens, coordinates, or private notes.
  by={}
  for k in self.shared:
   n=self.notes[k];by.setdefault(n.phase.revision,{}).setdefault(n.post,set()).add(n.value)
  complete={}
  for revision,phase in by.items():
   if all(len(phase.get(post,set()))==1 for post in Post):complete[revision]=tuple(next(iter(phase[post]))for post in Post)
  # Require consecutive known revisions A/B/A. Never collapse an unknown gap or conflict.
  if pattern is not None and (not isinstance(pattern,tuple) or not 2<=len(pattern)<=16 or any(not isinstance(row,tuple) or len(row)!=2 or any(type(v)is not Value or v is Value.UNKNOWN for v in row) for row in pattern)):raise ValueError("synthetic comparison pattern")
  # A conflicting shared reading stays visible; do not mask it with a successful segment elsewhere.
  if any(any(len(v)>1 for v in posts.values())for posts in by.values()):return 'divergent-observations'
  if pattern is not None:
   for i in sorted(complete):
    if tuple(complete.get(i+j)for j in range(len(pattern)))==pattern:return 'pattern-observed'
  if any(a!=b for a,b in complete.values()):return 'disagreement-observed'
  return 'insufficient'
