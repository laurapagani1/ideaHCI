"""Local synthetic event journal. Single writer; not an authenticated audit system."""
import json, os
from pathlib import Path
from arbitration import Event, batch
from mediation import Ballot
from engine import F

def encode(e):
    v=e.value
    if e.kind=='feasibility': v=[v[0],v[1].value]
    return dict(kind=e.kind,actor=e.actor,value=v,revision=e.revision)
def decode(d):
    d=dict(d)
    if d['kind']=='feasibility': d['value']=(d['value'][0],F(d['value'][1]))
    return Event(**d)
class Journal:
    def __init__(self,path):
        self.path=Path(path); self.state=Ballot(); self.history=[]
        if self.path.exists():
            for line in self.path.read_text().splitlines():
                row=json.loads(line); self._apply(row)
    def _apply(self,row):
        if row['seq']!=len(self.history)+1: raise ValueError('invalid sequence')
        state,notes=batch(self.state,[decode(e) for e in row['events']]); self.state=state; self.history.append(row); return notes
    def append(self,events):
        row={'seq':len(self.history)+1,'events':[encode(e) for e in events]}
        state,notes=batch(self.state,[decode(e) for e in row['events']])
        with self.path.open('a',encoding='utf8') as f:
            f.write(json.dumps(row,sort_keys=True)+'\n'); f.flush(); os.fsync(f.fileno())
        self.state=state; self.history.append(row); return notes
